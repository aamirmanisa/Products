#!/usr/bin/env python3
"""Add a curated entry to README.md and synchronize catalog stats.

Example:
  python3 scripts/add_item.py \
    --title "Lodge 12-Inch Cast Iron Skillet" \
    --url "https://www.lodgecastiron.com/product/round-cast-iron-classic-skillet?utm_source=x" \
    --desc "Pre-seasoned American cast iron skillet built to last generations." \
    --cat "Kitchen" \
    --kind "Products" \
    --origin "USA"
"""
import argparse
import os
import re
import subprocess
import sys
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
README_PATH = os.path.join(ROOT, "README.md")

STRIP_PARAM_PREFIXES = ("utm_",)
STRIP_PARAM_EXACT = {"fbclid", "gclid", "tag", "msclkid", "mc_eid", "ref_src", "igshid", "ref"}
AMAZON_ASIN_RE = re.compile(r"^https://www\.amazon\.(?:com|ca|co\.uk|com\.mx)/(?:[^/]+/)?dp/([A-Z0-9]{10})")


def clean_url(raw_url: str) -> str:
    url = raw_url.strip()
    if not url.startswith("https://"):
        raise ValueError(f"URL must start with https:// (got: {url})")
    parsed = urlparse(url)
    kept_params = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=True)
        if k.lower() not in STRIP_PARAM_EXACT
        and not any(k.lower().startswith(p) for p in STRIP_PARAM_PREFIXES)
    ]
    path = parsed.path.replace("(", "%28").replace(")", "%29")
    query = urlencode(kept_params, doseq=True)
    cleaned = urlunparse((parsed.scheme, parsed.netloc, path, parsed.params, query, parsed.fragment))
    return cleaned


def normalize_url(url: str) -> str:
    return url.rstrip("/").replace("https://www.", "https://").lower()


def extract_asin(url: str) -> str | None:
    m = AMAZON_ASIN_RE.match(url)
    return m.group(1) if m else None


def find_duplicate(content: str, url: str) -> str | None:
    target_norm = normalize_url(url)
    target_asin = extract_asin(url)
    for i, line in enumerate(content.splitlines(), 1):
        for m in re.finditer(r"\[([^\]]+)\]\((https://[^)]+)\)", line):
            existing_url = m.group(2).strip()
            if normalize_url(existing_url) == target_norm:
                return f"L{i}: URL already exists for '{m.group(1)}'"
            if target_asin and extract_asin(existing_url) == target_asin:
                return f"L{i}: Amazon ASIN {target_asin} already exists for '{m.group(1)}'"
    return None


def target_subsection(kind: str) -> str:
    k = kind.strip().lower()
    if k in ("brand", "brands", "company", "companies"):
        return "Companies"
    if k in ("site", "sites"):
        return "Sites"
    return "Products"


def insert_entry(content: str, category: str, kind: str, entry_line: str) -> str:
    lines = content.splitlines(keepends=True)
    cat_header = f"## {category.strip()}"
    cat_start = None
    cat_end = len(lines)

    for i, line in enumerate(lines):
        s = line.strip()
        if s == cat_header:
            cat_start = i
            continue
        if cat_start is not None and s.startswith("## "):
            cat_end = i
            break

    if cat_start is None:
        raise ValueError(f"Category '{category}' not found in README.md")

    sub_name = target_subsection(kind)
    sub_header = f"### {sub_name}"
    sub_start = None
    sub_end = cat_end

    for i in range(cat_start + 1, cat_end):
        s = lines[i].strip()
        if s == sub_header:
            sub_start = i
            continue
        if sub_start is not None and s.startswith("### "):
            sub_end = i
            break

    if sub_start is not None:
        # Insert after the last bullet item inside this subsection
        insert_idx = sub_start + 1
        for i in range(sub_start + 1, sub_end):
            if lines[i].lstrip().startswith(("- ", "* ", "+ ")):
                insert_idx = i + 1
        lines.insert(insert_idx, entry_line + "\n")
    else:
        # Create subsection right before cat_end (trimming trailing blank lines neatly)
        insert_idx = cat_end
        while insert_idx > cat_start + 1 and lines[insert_idx - 1].strip() == "":
            insert_idx -= 1
        block = f"\n{sub_header}\n{entry_line}\n"
        lines.insert(insert_idx, block)

    return "".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Add a new item to README.md and sync stats.")
    parser.add_argument("--title", required=True, help="Display title of the product/brand/site")
    parser.add_argument("--url", required=True, help="Direct HTTPS URL")
    parser.add_argument("--desc", required=True, help="Concise description")
    parser.add_argument("--cat", required=True, help="Category name matching a ## heading in README.md")
    parser.add_argument("--kind", default="Products", choices=["Products", "Brands", "Sites"], help="Subsection kind")
    parser.add_argument("--origin", default="", help="Optional country of origin")
    parser.add_argument("--dry-run", action="store_true", help="Print the entry without writing files")
    args = parser.parse_args()

    url = clean_url(args.url)
    with open(README_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    dup = find_duplicate(content, url)
    if dup:
        print(f"ERROR: Duplicate entry detected ({dup})", file=sys.stderr)
        sys.exit(1)

    origin = args.origin.strip()
    title = args.title.strip()
    desc = args.desc.strip().rstrip(".")
    if origin:
        entry_line = f"- [{title}]({url}) ({origin}) — {desc}"
    else:
        entry_line = f"- [{title}]({url}) — {desc}"

    updated = insert_entry(content, args.cat, args.kind, entry_line)

    if args.dry_run:
        print(f"[dry-run] Would insert under '## {args.cat}' / '### {target_subsection(args.kind)}':")
        print(f"  {entry_line}")
        return

    with open(README_PATH, "w", encoding="utf-8") as f:
        f.write(updated)
    print(f"Added to '{args.cat}' ({args.kind}): {entry_line}")

    subprocess.run([sys.executable, os.path.join(SCRIPT_DIR, "sync_stats.py")], check=True)


if __name__ == "__main__":
    main()
