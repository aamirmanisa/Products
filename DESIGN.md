# Products · The Product Museum

A cream canvas, charcoal type, burnt orange accents and muted olive details frame six original object studies. The lamp on the masthead introduces the collection. The same SVG plates act as navigation in the README and on the site.

## Editing the museum

- [Catalog](data/catalog.json) contains stable records. [Categories](data/categories.json) defines the department and the tip shown in each guide.
- [Collections](data/collections.json) defines a plate key, three numeric record IDs, an editorial note and web filters. Each key resolves to an SVG in assets/plates. Keep the 360 × 252 viewBox.
- [Generator](scripts/sync_stats.py) owns the Markdown pages. [Builder](scripts/build_site.py) embeds the six plates, [page template](assets/layout.html), [styles](assets/directory.css) and [behavior](assets/directory.js) into the offline site.

## Interaction

Every shelf opens a filtered catalog on the website and a written guide on GitHub. Keep the collection's text label legible in both contexts. A department narrows the category menu. Selecting a usage group clears the older type filter. Filter URLs carry no saved URLs. Comparison tracks individual objects even when links match.

Check a 320 px phone, a tablet and desktop in both color schemes. Test the visible keyboard focus, reduced motion, filters, quick search, compare dialog and bookmark import before release.
