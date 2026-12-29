# Products design guide

The catalog uses cream paper (#F9F7EE), forest green (#215740) and serif titles. Three original illustrations lead to coffee gear, travel and audio. List view starts with specifications and descriptions in adjacent columns. The catalog reads the README in order, so keep the category headings alphabetical.

## Finding entries

Use the category selector to narrow results, then choose up to four entries with ⇄. The comparison uses catalog fields and displays a dash for missing details. The selection stays in memory for the current page. At 720 px and below, cards stack and the navigation splits into two rows.

**Save search** stores the current query parameters in this browser. Removing a saved search leaves starred entries intact. **Copy view link** includes the search and filters in the URL. Share it only when the query is suitable for sharing. Shuffle changes the current order temporarily. Starred entries stay local and have their own JSON export.

## Maintaining the design

Edit [layout.html](assets/layout.html) for page structure, [directory.css](assets/directory.css) for styling and [directory.js](assets/directory.js) for interaction. The [builder](scripts/build_site.py) embeds these assets in the static page and includes all three in the offline cache version. Keep the README banners legible in both themes.

Run these checks from the repository root.

```sh
python3 scripts/sync_stats.py --check
python3 scripts/validate.py
python3 scripts/build_site.py
python3 -m http.server 8000 --directory site
```

Try a saved search after reloading, switch between list and cards, open an entry, and check the empty state. Test with a keyboard, reduced motion and both color schemes.
