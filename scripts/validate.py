#!/usr/bin/env python3
"""Reusable validator and linter for the Products directory."""
import os
from pathlib import Path
from catalog import CATEGORIES, read, slug
from sync_stats import generate
import re
import subprocess
import sys
from collections import defaultdict
from urllib.parse import parse_qsl, urlparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
REQUIRED_DOCS = ("README.md", "CONTRIBUTING.md", "DESIGN.md")

TRACKING_PARAM_PREFIXES = ("utm_",)
TRACKING_PARAM_EXACT = {"fbclid", "gclid", "tag", "msclkid", "mc_eid", "ref_src", "igshid"}
AMAZON_ASIN_RE = re.compile(r"^https://www\.amazon\.(?:com|ca|co\.uk|com\.mx)/(?:[^/]+/)?dp/([A-Z0-9]{10})")


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"`|\*\*|\*|__|_", "", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"[^\w\s-]", "", s, flags=re.U)
    s = re.sub(r"\s+", "-", s.strip())
    return s


def extract_anchors(raw: str) -> set[str]:
    anchors = set()
    for aid in re.findall(r'<a\s+id="([^"]+)"', raw):
        anchors.add(aid.lower())
    seen_slugs = defaultdict(int)
    for line in raw.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            sl = slugify(m.group(2).strip())
            anchors.add(f"{sl}-{seen_slugs[sl]}" if seen_slugs[sl] else sl)
            seen_slugs[sl] += 1
    return anchors


def has_tracking_params(url: str) -> list[str]:
    parsed = urlparse(url)
    bad = []
    for k, _v in parse_qsl(parsed.query, keep_blank_values=True):
        kl = k.lower()
        if kl in TRACKING_PARAM_EXACT or any(kl.startswith(p) for p in TRACKING_PARAM_PREFIXES):
            bad.append(k)
    return bad


def check_required_docs(errors: list[str]) -> None:
    for doc in REQUIRED_DOCS:
        path = os.path.join(ROOT, doc)
        if not os.path.isfile(path):
            errors.append(f"Missing required doc: {doc}")


def check_doc_relative_links(doc_name: str, errors: list[str]) -> None:
    path = os.path.join(ROOT, doc_name)
    if not os.path.isfile(path):
        return
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    anchors = extract_anchors(raw)
    doc_dir = os.path.dirname(path)
    in_fence = False

    for i, line in enumerate(raw.splitlines(), 1):
        if line != line.rstrip():
            errors.append(f"{doc_name}:L{i}: trailing whitespace")
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        urls = re.findall(r"\[[^\]]*\]\(([^)]*)\)", line)
        urls += re.findall(r'(?:src|srcset|href)="([^"]+)"', line)
        for url in urls:
            url = url.strip()
            if not url or url.startswith(("https://", "http://", "mailto:")):
                continue
            if url.startswith("#"):
                if url[1:].lower() not in anchors:
                    errors.append(f"{doc_name}:L{i}: broken internal anchor {url}")
                continue
            target_path, _, _anchor = url.partition("#")
            target_path = target_path.split("?", 1)[0]
            if not target_path:
                continue
            resolved = os.path.normpath(os.path.join(doc_dir, target_path))
            if not os.path.exists(resolved):
                errors.append(f"{doc_name}:L{i}: broken relative link '{url}'")
            elif _anchor and resolved.endswith(".md"):
                if _anchor not in extract_anchors(Path(resolved).read_text(encoding="utf-8")):
                    errors.append(f"{doc_name}:L{i}: missing anchor in {url}")


def check_entries(errors, warnings):
    entries = read()
    asins = {}
    shared = defaultdict(list)
    for row in entries:
        url, key = row["url"], row["id"]
        if has_tracking_params(url):
            errors.append(f"{key}: tracking parameters in {url}")
        match = AMAZON_ASIN_RE.match(url)
        if match:
            asin = match.group(1)
            if asin in asins:
                errors.append(f"{key}: duplicate ASIN {asin} with {asins[asin]}")
            asins[asin] = key
        else:
            shared[url.rstrip("/").replace("https://www.", "https://").lower()].append(key)
    for url, keys in shared.items():
        if len(keys) > 1:
            warnings.append(f"Shared URL {url} ({', '.join(keys)})")
    if list(CATEGORIES) != sorted(CATEGORIES, key=str.lower):
        errors.append("Keep category definitions in alphabetical order")
    if {row["category"] for row in entries} != set(CATEGORIES):
        errors.append("Every category must have entries")
    if len({slug(c) for c in CATEGORIES}) != len(CATEGORIES):
        errors.append("Category filenames collide")
    return len(entries)


def check_sync_stats(errors: list[str]) -> None:
    res = subprocess.run(
        [sys.executable, os.path.join(SCRIPT_DIR, "sync_stats.py"), "--check"],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        msg = (res.stdout + res.stderr).strip()
        errors.append(f"sync_stats check failed: {msg}")
    else:
        print(res.stdout.strip())


def main():
    errors: list[str] = []
    warnings: list[str] = []

    check_required_docs(errors)
    count = check_entries(errors, warnings)
    docs = set(REQUIRED_DOCS) | set(generate()) | {"guides/README.md", "methodology/README.md", "CHANGELOG.md"}
    for doc in sorted(docs):
        if not (Path(ROOT) / doc).is_file():
            errors.append(f"Missing {doc}")
        check_doc_relative_links(doc, errors)
    check_sync_stats(errors)

    if warnings:
        print(f"Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"  [warn] {w}")

    if errors:
        print(f"\nFound {len(errors)} error(s):")
        for e in errors[:50]:
            print(f"  - {e}")
        sys.exit(1)

    print(f"Validation passed ({count} entries, {len(docs)} documents, {len(warnings)} warning(s)).")


if __name__ == "__main__":
    main()
