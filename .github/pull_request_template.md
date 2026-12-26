## Summary

<!-- Briefly describe what you added, updated, or fixed. -->

## Entry Checklist

- [ ] Entry uses the standard format: `- [Brand & Product Name](https://example.com/product) — Concise description`
- [ ] Link uses `https://` directly to the product/brand page (no search pages or URL shorteners)
- [ ] No tracking, session, or affiliate parameters (`utm_*`, `fbclid=`, `gclid=`, `tag=`, `ref=`)
- [ ] Parentheses in URLs are percent-encoded (`(` → `%28`, `)` → `%29`)
- [ ] Not a duplicate (checked brand name and Amazon ASIN in `README.md`)
- [ ] Placed in the right alphabetical `##` category (and `### Companies` / `### Products` subsection)

## BIFL Criteria

- [ ] Durable materials / construction (or proven multi-year reliability)
- [ ] Repairable, serviceable, or backed by a meaningful warranty
- [ ] If submitting a general website, app, or software tool instead, consider [One Nomad](https://github.com/aamirmanisa/onenomad)

## Automated Checks

- [ ] Ran `python3 scripts/sync_stats.py` (if counts changed)
- [ ] Ran `python3 scripts/validate.py` and `python3 scripts/build_site.py`
