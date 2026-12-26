#!/usr/bin/env python3
"""Synchronize item, brand, and category counts across README.md and hero SVGs.

Uses the exact same parser as scripts/build_site.py so every displayed number
matches the live GitHub Pages catalog 1:1.

Usage:
  python3 scripts/sync_stats.py          # Update files in place
  python3 scripts/sync_stats.py --check  # Exit 1 if anything is out of sync
"""
import argparse
import os
import re
import sys
from collections import Counter

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import build_site  # noqa: E402


def compute_stats():
    categories, items = build_site.parse_readme()
    cat_counts = Counter(item["c"] for item in items)
    brand_count = sum(1 for item in items if item["k"] == "Brands")
    return len(items), brand_count, len(categories), cat_counts


def update_readme(content: str, total: int, brands: int, cats: int, cat_counts: Counter) -> str:
    # Hero image alt attribute
    content = re.sub(
        r'alt="Products — Buy-it-for-life directory of [0-9,]+\+? durable products, tools, and brands"',
        f'alt="Products — Buy-it-for-life directory of {total} durable products, tools, and brands"',
        content,
    )

    # Top badges (Links, Brands, Categories)
    content = re.sub(
        r'<img src="https://img\.shields\.io/badge/Links-[^"]*-1C1917\?style=flat-square" alt="[^"]*">',
        f'<img src="https://img.shields.io/badge/Links-{total}-1C1917?style=flat-square" alt="{total} Links">',
        content,
    )
    content = re.sub(
        r'<img src="https://img\.shields\.io/badge/Brands-[^"]*-1C1917\?style=flat-square" alt="[^"]*">',
        f'<img src="https://img.shields.io/badge/Brands-{brands}-1C1917?style=flat-square" alt="{brands} Brands">',
        content,
    )
    content = re.sub(
        r'<img src="https://img\.shields\.io/badge/Categories-[^"]*-1C1917\?style=flat-square" alt="[^"]*">',
        f'<img src="https://img.shields.io/badge/Categories-{cats}-1C1917?style=flat-square" alt="{cats} Categories">',
        content,
    )

    # Featured Categories table counts (matches | **[Category Name](#anchor)** | ... | N |)
    def repl_table_row(m):
        prefix, cat_name, mid, _old_count, suffix = m.groups()
        new_count = cat_counts.get(cat_name.strip(), int(_old_count))
        return f"{prefix}{cat_name}{mid}{new_count}{suffix}"

    lines = content.splitlines(keepends=True)
    in_featured = False
    out_lines = []
    for line in lines:
        stripped = line.strip()
        if stripped == "## Featured Categories":
            in_featured = True
        elif in_featured and stripped.startswith("## "):
            in_featured = False

        if in_featured:
            line = re.sub(
                r"^(\|\s*\*\*\[)([^\]]+)(\]\([^)]+\)\*\*\s*\|[^|]*\|\s*)(\d+)(\s*\|)",
                repl_table_row,
                line,
            )
        out_lines.append(line)

    return "".join(out_lines)


def update_hero_svg(content: str, total: int, brands: int, cats: int) -> str:
    content = re.sub(
        r'aria-label="Products — Curated buy-it-for-life directory of [0-9,]+\+? durable products, tools, and brands across \d+ categories"',
        f'aria-label="Products — Curated buy-it-for-life directory of {total} durable products, tools, and brands across {cats} categories"',
        content,
    )
    content = re.sub(
        r">([0-9,]+\+?\s+LINKS)<",
        f">{total} LINKS<",
        content,
    )
    content = re.sub(
        r">(\d+\s+CATEGORIES)<",
        f">{cats} CATEGORIES<",
        content,
    )
    content = re.sub(
        r">(\d+\s+BRANDS)<",
        f">{brands} BRANDS<",
        content,
    )
    return content


def main():
    parser = argparse.ArgumentParser(description="Sync Products catalog stats across README.md and hero SVGs.")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any file is out of sync without modifying files.")
    args = parser.parse_args()

    total, brands, cats, cat_counts = compute_stats()
    targets = [
        ("README.md", lambda c: update_readme(c, total, brands, cats, cat_counts)),
        ("assets/hero-light.svg", lambda c: update_hero_svg(c, total, brands, cats)),
        ("assets/hero-dark.svg", lambda c: update_hero_svg(c, total, brands, cats)),
    ]

    out_of_sync = []
    updated = []

    for rel_path, transform in targets:
        abs_path = os.path.join(ROOT, rel_path)
        if not os.path.exists(abs_path):
            print(f"ERROR: missing {rel_path}", file=sys.stderr)
            sys.exit(1)
        with open(abs_path, "r", encoding="utf-8") as f:
            original = f.read()
        new_content = transform(original)
        if new_content != original:
            if args.check:
                out_of_sync.append(rel_path)
            else:
                with open(abs_path, "w", encoding="utf-8") as f:
                    f.write(new_content)
                updated.append(rel_path)

    if args.check:
        if out_of_sync:
            print(
                f"Stats out of sync (expected {total} links, {brands} brands, {cats} categories): "
                + ", ".join(out_of_sync)
            )
            print("Run `python3 scripts/sync_stats.py` to update.")
            sys.exit(1)
        print(f"Stats in sync: {total} links, {brands} brands, {cats} categories.")
    else:
        if updated:
            print(f"Updated stats ({total} links, {brands} brands, {cats} categories): " + ", ".join(updated))
        else:
            print(f"All stats already up to date ({total} links, {brands} brands, {cats} categories).")


if __name__ == "__main__":
    main()
