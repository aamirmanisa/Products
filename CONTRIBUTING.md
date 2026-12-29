# Contributing to Products

[Suggest an entry](https://github.com/aamirmanisa/Products/issues/new?template=product-submission.yml&labels=submission) or open a pull request. Please include the exact model, a direct HTTPS link, a category and the reason to include it. Software and general web resources belong in [One Nomad](https://github.com/aamirmanisa/onenomad).

For consumables, identify the quantity or fit and why the item is useful. For durable goods, use the rubric below. No score is assigned on submission.

## BIFL Inclusion Rubric

Before submitting an item, make sure it passes at least **two** (ideally all) of these criteria:

1. **Repairability** — User-serviceable, modular, resoleable, or backed by readily available spare parts rather than glued disposable assemblies.
2. **Warranty** — Meaningful multi-year, limited-lifetime, or no-questions-asked repair/replacement guarantee from an accountable manufacturer.
3. **Materials & Construction** — Solid metals, full-grain leather, cast iron, forged steel, natural fibers, or commercial-grade polymers built to age gracefully.
4. **Multi-Year Track Record** — Proven longevity over years of real-world ownership rather than sponsored hype or brand-new drops.

## Add an entry

Edit [catalog.json](data/catalog.json) or use the helper below. Keep existing IDs stable. Use a fresh pr-N identifier, the original category spelling from [categories.json](data/categories.json), and one of Products, Brands or Sites for kind. Products also need a use value of Goods, Consumables or Unclassified. A submission without a use enters Unclassified for review. Optional fields include origin and section.

Use a direct HTTPS product URL without tracking parameters. Encode parentheses and avoid duplicate URLs or Amazon ASINs. Several historic entries share a manufacturer home page. Keep those distinct until a specific model URL is available.

```sh
python3 scripts/add_item.py --title "Maker and model" --url "https://example.com/product" --desc "What distinguishes this model" --cat Kitchen --kind Products --use Goods
```

Add --dry-run to preview. Edit the source JSON for corrections. Never renumber records. The generated category, collection, brand and README pages are replaced on sync.

## Reviews

Follow [the methodology](methodology/README.md). Only add a review object when evidence is complete. Set date to YYYY-MM-DD, basis to Researched or Owner tested, and include all seven case-sensitive criterion names from scripts/catalog.py. Each criterion has points (0–5), reason and source (HTTPS). Include duration and observations in the durability reason for owner tests. Never infer a warranty from a brand name.

## Checks

```sh
python3 scripts/sync_stats.py
python3 scripts/validate.py
python3 scripts/build_site.py
python3 scripts/test_catalog.py
python3 -m http.server 8000 --directory site
```

Commit the source and regenerated pages together. Review the diff for unintended URL, category or count changes.
