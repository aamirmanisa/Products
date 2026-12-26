# Contributing to Products

Thanks for contributing to **Products**! This directory focuses on **specific, durable, buy-it-for-life items and SKUs** (organized by category and use-case).

> Looking to submit a general website, brand, app, or software tool instead? Please open a PR on the companion [One Nomad](https://github.com/aamirmanisa/onenomad) repository.

## Entry Format

Use a single line per entry with an em-dash (`—`):

```markdown
- [Brand & Product Name](https://example.com/product-page) — Concise description of what it is and why it's notable
```

## Guidelines

1. **Use HTTPS only** (`https://`). No `http://` links.
2. **Link directly to the product page** whenever possible (avoid search-results URLs like `/s?k=...` or `/search/`).
3. **No tracking or session parameters** (`utm_*`, `ref=`, `fbclid=`, `gclid=`, `pli=1`, affiliate tags).
4. **Percent-encode parentheses** in URLs (`(` → `%28`, `)` → `%29`) so Markdown links render cleanly.
5. **Avoid duplicates** — search `README.md` for the brand name and Amazon ASIN before adding.
6. **Keep formatting clean** — no trailing whitespace and keep top-level `##` categories in alphabetical order.

## Automated Checks

Pull requests automatically run `.github/workflows/check-readme.yml` to verify formatting, anchors, HTTPS links, and duplicate Amazon ASINs.
