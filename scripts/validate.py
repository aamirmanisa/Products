#!/usr/bin/env python3
"""Reusable validator and linter for the Products directory."""
import os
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
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        for m in re.finditer(r"\[([^\]]*)\]\(([^)]*)\)", line):
            url = m.group(2).strip()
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


def check_readme(errors: list[str], warnings: list[str]) -> tuple[int, int]:
    path = os.path.join(ROOT, "README.md")
    with open(path, "r", encoding="utf-8") as f:
        raw = f.read()
    lines = raw.splitlines()
    anchors = extract_anchors(raw)

    headings = []
    seen_asins = {}
    shared_non_amazon = defaultdict(list)
    skip_h2 = {"resources", "contents", "featured categories", "contribute in 60 seconds"}
    categories = []
    in_fence = False

    for i, line in enumerate(lines, 1):
        if line.strip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue

        if line != line.rstrip():
            errors.append(f"README.md:L{i}: trailing whitespace")

        mh = re.match(r"^(#{1,6})\s+(.*)$", line)
        if mh:
            level = len(mh.group(1))
            htext = mh.group(2).strip()
            headings.append((i, level, htext))
            if level == 2 and htext.lower() not in skip_h2:
                categories.append((i, htext))

        # Detect trailing URL fragments caused by unescaped parens
        if re.search(r"\]\(https?://[^)]*\([^)]*\)", line):
            errors.append(f"README.md:L{i}: unescaped parenthesis inside markdown link URL")

        for m in re.finditer(r"\[([^\]]*)\]\(([^)]*)\)", line):
            text, url = m.group(1), m.group(2).strip()
            if not text.strip():
                errors.append(f"README.md:L{i}: empty link text for {url}")
            if not url:
                errors.append(f"README.md:L{i}: empty URL for [{text}]")
                continue
            if url.startswith("#"):
                if url[1:].lower() not in anchors:
                    errors.append(f"README.md:L{i}: broken internal anchor {url}")
                continue
            if url.startswith("http://"):
                errors.append(f"README.md:L{i}: non-HTTPS URL {url}")
                continue
            if not re.match(r"^https://", url):
                # Relative links already checked by check_doc_relative_links
                continue
            if "(" in url:
                errors.append(f"README.md:L{i}: unescaped '(' in URL {url}")

            bad_params = has_tracking_params(url)
            if bad_params:
                errors.append(f"README.md:L{i}: tracking/affiliate param(s) {bad_params} in {url}")

            asin_m = AMAZON_ASIN_RE.match(url)
            if asin_m:
                asin = asin_m.group(1)
                if asin in seen_asins:
                    errors.append(
                        f"README.md:L{i}: duplicate Amazon ASIN {asin} (already on L{seen_asins[asin]})"
                    )
                else:
                    seen_asins[asin] = i
            elif line.lstrip().startswith(("- ", "* ", "+ ")):
                norm = url.rstrip("/").replace("https://www.", "https://").lower()
                if "github.com/aamirmanisa/" not in norm and not url.startswith("#"):
                    shared_non_amazon[norm].append((i, text))

    # Alphabetical category order check
    cat_names = [c[1] for c in categories]
    sorted_names = sorted(cat_names, key=lambda s: s.lower())
    if cat_names != sorted_names:
        for idx, (got, exp) in enumerate(zip(cat_names, sorted_names)):
            if got != exp:
                line_no = categories[idx][0]
                errors.append(
                    f"README.md:L{line_no}: category '{got}' is out of alphabetical order (expected '{exp}')"
                )
                break

    # Report intentional non-Amazon shared URLs as warnings
    for norm_url, occurrences in sorted(shared_non_amazon.items()):
        if len(occurrences) > 1:
            locs = ", ".join(f"L{ln} ({lbl})" for ln, lbl in occurrences)
            warnings.append(f"Shared non-Amazon URL {norm_url} appears {len(occurrences)}x: {locs}")

    return len(lines), len(headings)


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
    for doc in REQUIRED_DOCS:
        check_doc_relative_links(doc, errors)
    line_count, heading_count = check_readme(errors, warnings)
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

    print(f"Validation passed ({line_count} lines, {heading_count} headings, {len(warnings)} warning(s)).")


if __name__ == "__main__":
    main()
