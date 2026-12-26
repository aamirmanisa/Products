# Contributing to Products

Thanks for contributing to **Products**! This directory focuses on **specific, durable, buy-it-for-life items and SKUs** (organized by category and use-case).

> Looking to submit a general website, brand, app, or software tool instead? Please open a PR on the companion [One Nomad](https://github.com/aamirmanisa/onenomad) repository.

## BIFL Inclusion Rubric

Before submitting an item, make sure it passes at least **two** (ideally all) of these criteria:

1. **Repairability** — User-serviceable, modular, resoleable, or backed by readily available spare parts rather than glued disposable assemblies.
2. **Warranty** — Meaningful multi-year, limited-lifetime, or no-questions-asked repair/replacement guarantee from an accountable manufacturer.
3. **Materials & Construction** — Solid metals, full-grain leather, cast iron, forged steel, natural fibers, or commercial-grade polymers built to age gracefully.
4. **Multi-Year Track Record** — Proven longevity over years of real-world ownership rather than sponsored hype or brand-new drops.

## Entry Format

Use a single line per entry with an em-dash (`—`):

```markdown
- [Brand & Product Name](https://example.com/product-page) — Concise description of what it is and why it's notable
```

For heritage brands under `### Companies`, include the country of origin in parentheses:

```markdown
- [Brand Name](https://example.com/) (Country) — Concise description of what they make
```

## Guidelines

1. **Use HTTPS only** (`https://`). No `http://` links.
2. **Link directly to the product page** whenever possible (avoid search-results URLs like `/s?k=...` or `/search/`).
3. **No tracking or session parameters** (`utm_*`, `ref=`, `fbclid=`, `gclid=`, `tag=`, affiliate links).
4. **Percent-encode parentheses** in URLs (`(` → `%28`, `)` → `%29`) so Markdown links render cleanly.
5. **Avoid duplicates** — search `README.md` for the brand name and Amazon ASIN before adding.
6. **Keep formatting clean** — no trailing whitespace and keep top-level `##` categories in alphabetical order.

## Quick Local CLI Helper

You can add an entry cleanly (with automatic URL cleaning, duplicate checks, and stat syncing) using:

```bash
python3 scripts/add_item.py \
  --title "Brand & Product Name" \
  --url "https://example.com/product-page" \
  --desc "Concise description" \
  --cat "Kitchen" \
  --kind "Products"
```

## Automated Checks

Run the full validation and build suite locally before opening a PR:

```bash
python3 scripts/sync_stats.py   # Keep README & hero SVG counts in sync
python3 scripts/validate.py     # Check links, HTTPS, tracking params, ASINs, order, stats
python3 scripts/build_site.py   # Smoke-test the static catalog build
```

Pull requests automatically run `.github/workflows/check-readme.yml`, which executes `scripts/validate.py` and `scripts/build_site.py`.
