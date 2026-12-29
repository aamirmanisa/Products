#!/usr/bin/env python3
"""Add a curated entry to data/catalog.json and synchronize catalog stats.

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
from catalog import SOURCE, read, serialize, USES
import os
import re
import subprocess
import sys
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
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


def main():
    parser = argparse.ArgumentParser(description="Add a new item to data/catalog.json and sync stats.")
    parser.add_argument("--title", required=True, help="Display title of the product/brand/site")
    parser.add_argument("--url", required=True, help="Direct HTTPS URL")
    parser.add_argument("--desc", required=True, help="Concise description")
    parser.add_argument("--cat", required=True, help="Category name from data/categories.json")
    parser.add_argument("--kind", default="Products", choices=["Products", "Brands", "Sites"], help="Subsection kind")
    parser.add_argument("--origin", default="", help="Optional country of origin")
    parser.add_argument("--dry-run", action="store_true", help="Print the entry without writing files")
    parser.add_argument("--use", choices=USES, default="Unclassified")
    args = parser.parse_args()

    url = clean_url(args.url)
    entries = read()
    for other in entries:
        if (normalize_url(url) == normalize_url(other["url"]) or
                (extract_asin(url) and extract_asin(url) == extract_asin(other["url"]))):
            parser.error(f"Duplicate URL or ASIN for {other['title']}")
    number = max(int(e["id"][3:]) for e in entries) + 1
    record = dict(id=f"pr-{number}", category=args.cat.strip(), kind=args.kind,
                  title=args.title.strip(), url=url, description=args.desc.strip())
    if args.kind == "Products":
        record["use"] = args.use
    if args.origin.strip():
        record["origin"] = args.origin.strip()
    entries.append(record)
    content = serialize(entries)
    if args.dry_run:
        print(record)
        return
    SOURCE.write_text(content, encoding="utf-8")
    print(f"Added {record['id']} to {args.cat}")

    subprocess.run([sys.executable, os.path.join(SCRIPT_DIR, "sync_stats.py")], check=True)


if __name__ == "__main__":
    main()
