#!/usr/bin/env python3
"""Generate the visitor-facing museum and guides from the editable catalog."""
import argparse
import json
from collections import Counter
from pathlib import Path
from catalog import ROOT, CATEGORIES, SITE, browse, read, score, slug

DEPARTMENTS = ["Home & Living", "Kitchen & Food", "Technology & Audio",
               "Style & Personal Care", "Health & Wellness", "Tools & Property",
               "Travel & Automotive"]
REPO = "https://github.com/aamirmanisa/Products"


def link(item):
    return f"[{item['title']}]({item['url']})"


def category_guide(name, rows):
    page = f"""# {name}

[All departments](../README.md#departments) · [Open on the site]({browse(cat=name)}) · [How we evaluate](../methodology/README.md)

{CATEGORIES[name]['tip']}

"""
    for group in ("Goods", "Consumables", "Unclassified", "Brands", "Sites"):
        group_rows = [r for r in rows if r.get("use", r["kind"]) == group]
        if not group_rows:
            continue
        page += f"## {group} · {len(group_rows)}\n\n"
        for section in dict.fromkeys(r.get("section") for r in group_rows):
            if section:
                page += f"### {section}\n\n"
            for row in group_rows:
                if row.get("section") != section:
                    continue
                origin = f" ({row['origin']})" if row.get("origin") else ""
                page += f"- {link(row)}{origin} — {row['description']}\n"
                if row.get("review"):
                    review = row["review"]
                    page += f"  - {score(row)}/100 · {review['basis']} · {review['date']}\n"
                    from catalog import WEIGHTS
                    for field in WEIGHTS:
                        note = review[field]
                        page += f"  - [{field}]({note['source']}) · {note['points']}/5 — {note['reason']}\n"
            page += "\n"
    if "wishlist" in CATEGORIES[name]:
        page += "## Unlinked wishlist\n\n" + CATEGORIES[name]["wishlist"] + "\n\n"
    return page + "[Back to departments](../README.md#departments)\n"


def profiles(brands, entries):
    page = """# Brand directory

[Explore the catalog](../README.md) · [Compare brands online](https://aamirmanisa.github.io/Products/?type=Brands)

Origin is the catalog’s brand location. Manufacturing location, repair service and warranty can vary by model and market. Check these details with the maker. The related links below search the catalog by name.

"""
    for letter in sorted({r["title"][0].upper() for r in brands}):
        page += f"## {letter}\n\n"
        for r in brands:
            if r["title"][0].upper() != letter:
                continue
            page += f"### {link(r)}\n\n{r.get('origin', 'Origin unlisted')} · [{r['category']}](../categories/{slug(r['category'])}.md)\n\n{r['description']}\n\n"
            if any(r["title"].lower() in x["title"].lower() and x["kind"] == "Products" for x in entries):
                page += f"[Find matching items]({browse(q=r['title'], type='Products')})\n\n"
    return page.rstrip() + "\n"


def generate():
    entries = read()
    by_id = {r["id"]: r for r in entries}
    brands = sorted((r for r in entries if r["kind"] == "Brands"), key=lambda x: x["title"].casefold())
    counts = Counter(r.get("use", r["kind"]) for r in entries)
    pages = {"brands/README.md": profiles(brands, entries)}
    collections = json.loads((ROOT / "data/collections.json").read_text(encoding="utf-8"))
    page = f"""<a id="products"></a>
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <img src="assets/hero-light.svg" width="100%" alt="Products — Buy less. Choose better. Keep longer.">
</picture>

<p align="center">
  <strong><a href="{SITE}">Explore the catalog</a></strong>　 /　 <a href="#departments">Departments</a>　 /　 <a href="brands/README.md">Brand directory</a>　 /　 <a href="methodology/README.md">Our standards</a>
</p>

**{len(entries):,} entries　 ·　 {len(brands)} brands　 ·　 {len(CATEGORIES)} categories　 ·　 {len(DEPARTMENTS)} departments**

Find everyday objects worth keeping and the supplies you use along the way. Start with a collection or [compare up to four entries]({SITE}) using ⇄ on the site.

## Featured collections

"""
    for i, col in enumerate(collections):
        key, name = col["key"], col["name"]
        plate = f"assets/plates/{key}.svg"
        if not (ROOT / plate).is_file():
            raise ValueError(plate)
        page += f'<a href="collections/{key}.md"><img src="{plate}" width="32%" alt="{name}"></a>'
        if i % 3 == 2:
            page += "\n\n"
        guide = f"# {name}\n\n{col['guide']}\n\n"
        for number in col["ids"]:
            item = by_id[f"pr-{number}"]
            guide += f"### {link(item)}\n\n{item['description']}\n\n"
        pages[f"collections/{key}.md"] = guide + f"[Browse the collection]({browse(**col['filters'])}) · [Buying guide](../guides/README.md) · [All collections](../README.md#featured-collections)\n"
    page += f"""## How do you use it?

| Browse | What to look for |
| --- | --- |
| [Reusable goods · {counts['Goods']}]({browse(use='Goods')}) | Maintenance, repair options and replacement parts |
| [Consumables · {counts['Consumables']}]({browse(use='Consumables')}) | Pack size, refills and cost per use |
| [Brands · {counts['Brands']}](brands/README.md) | Specialties, listed origin and maker links |
| [Specialty sites · {counts['Sites']}]({browse(type='Sites')}) | Shops and directories for further research |
"""
    if counts["Unclassified"]:
        page += f"| [Awaiting classification · {counts['Unclassified']}]({browse(use='Unclassified')}) | New entries pending review |\n"
    page += """
A listing records a lead. It carries no durability guarantee or claim of personal testing. [See how the Products Score works](methodology/README.md).

<a id="contents"></a>

## Departments

"""
    if {c["department"] for c in CATEGORIES.values()} != set(DEPARTMENTS):
        raise ValueError("Department index is incomplete")
    for i, department in enumerate(DEPARTMENTS, 1):
        names = [n for n, c in CATEGORIES.items() if c["department"] == department]
        page += f"### {i:02}　{department}\n\n"
        for name in names:
            path = f"categories/{slug(name)}.md"
            rows = [r for r in entries if r["category"] == name]
            pages[path] = category_guide(name, rows)
            page += f'<a id="{slug(name)}"></a>\n\n**[{name}]({path})** · {len(rows)} entries　 [Search]({browse(cat=name)})\n\n'
        page += f"[Browse all of {department}]({browse(department=department)})\n\n"
    page += f"""## Before you buy

[Read the buying and care guide](guides/README.md) · [Compare brands]({browse(type='Brands')}) · [Open saved links]({browse(view='saved')})

Stars save destination URLs in this browser. Two models can share a link. Use ⇄ to compare the individual models before you leave the page.

<a id="contribute-in-60-seconds"></a>

## Help improve Products

[Suggest an entry]({REPO}/issues/new?template=product-submission.yml&labels=submission) · [Report a broken link]({REPO}/issues/new?template=broken-link.yml&labels=broken-link) · [Discuss a category]({REPO}/discussions)

For a correction, include the model, region and source. [Contributor guide](CONTRIBUTING.md) · [Changes](CHANGELOG.md) · [Design](DESIGN.md)

---

[JSON catalog](data/catalog.json) · [RSS]({SITE}feed.xml) · [Text index]({SITE}llms.txt) · [One Nomad](https://github.com/aamirmanisa/onenomad) · [License](LICENSE) · [Conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [Back to top](#products)
"""
    pages["README.md"] = page
    return pages


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    pages = generate()
    stale = []
    for name, content in pages.items():
        target = ROOT / name
        if target.exists() and target.read_text(encoding="utf-8") == content:
            continue
        if args.check:
            stale.append(name)
        else:
            target.parent.mkdir(exist_ok=True)
            target.write_text(content, encoding="utf-8")
    if stale:
        raise SystemExit("Run scripts/sync_stats.py to refresh " + ", ".join(stale))
    print(f"{len(pages)} museum pages synchronized.")


if __name__ == "__main__":
    main()
