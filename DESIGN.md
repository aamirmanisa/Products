# Products — Design System (`DESIGN.md`)

A calm, enduring "Buy It For Life" design system (**Swiss Curated v2**) modeled after workshop manuals and heirloom product catalogs. Used across the GitHub README, SVG hero banners, social cards, and the searchable GitHub Pages site.

## 1. Visual Theme & Atmosphere
Grounded, practical, and built to last. **Products** curates 776 durable physical items and heritage brands—the visual language emphasizes clarity, hairline structure, generous whitespace, and tactile neutrals over flashy ecommerce noise.

## 2. Color Palette & Roles

### Light Mode (Swiss Curated v2)
- **Paper Canvas** (`#FAF8F4`) — Warm archival page canvas evoking uncoated catalog paper.
- **Tinted Surface** (`#F2EFE8`) — Subtle card headers, social card frame, and filter rails.
- **Pure White** (`#FFFFFF`) — Elevated card, input, and modal surfaces.
- **Ink Charcoal** (`#1C1917`) — Primary headings, product names, and strong contrast text.
- **Secondary Slate** (`#5E5952`) — Descriptions, category counts, and secondary labels.
- **Hairline Rule** (`#E3DFD6`) — 1px structural borders and dividers.
- **Heritage Forest** (`#2F5D46`) — Primary accent for active filters, focus outlines, and interactive highlights.
- **Warm Brass** (`#B45309`) — Sparing secondary accent for origin/retailer badges and highlight markers.

### Dark Mode (Swiss Curated v2)
- **Obsidian Canvas** (`#0A0A0A`) — High-contrast dark page canvas.
- **Dark Surface** (`#141414`) — Elevated card and input surfaces.
- **Warm Cream** (`#F5F5F4`) — Primary headings and product titles.
- **Muted Neutral** (`#A8A29E`) — Descriptions and metadata.
- **Subtle Rule** (`#262626`) — Hairline borders.
- **Sage Accent** (`#6EE7B7`) — Primary interactive accent in dark mode.
- **Amber Signal** (`#F59E0B`) — Secondary accent paired with emerald in the favicon mark.

## 3. Typography Rules
- **Display & Body:** `DM Sans` (`DM Sans, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`), tight display tracking (`-0.025em` to `-0.04em`), crisp `14px–15px` body copy with `1.5` line-height.
- **Metadata / Counts / Origins:** `JetBrains Mono` (`JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace`) for tabular alignment of counts, domains, retailers, and shortcut hints.

## 4. Brand Assets & Marks
- **Favicon Mark (`site/favicon.svg`, `site/favicon.ico`):** Circular dark workshop mark (`#1C1917`) with an intersecting horizontal amber bar (`#F59E0B`) and vertical emerald bar (`#6EE7B7`).
- **Social Card (`assets/og-image.png`, `site/og-image.png`, `site/og-image.svg`):** `1200×630` crisp PNG rendered from the SVG master via Playwright, featuring live catalog item, heritage brand, and category counts.
- **README Hero Banners (`assets/hero-light.svg`, `assets/hero-dark.svg`):** Dual light/dark variants loaded via `<picture>` and kept in sync by `scripts/sync_stats.py`.
- **Live Site Previews (`assets/preview-light.png`, `assets/preview-dark.png`):** `1280×720` Playwright screenshots of the rendered GitHub Pages catalog in both color schemes.

## 5. Layout Principles & Anti-Patterns
- **8px spacing rhythm** across grids, cards, and modals.
- **Responsive container** with clean 1/2/3-column card grid and keyboard command palette (`⌘K` / `Ctrl+K`).
- **Zero-tracker static architecture:** strict CSP, SHA-256 content-hashed Service Worker (`sw.js`), RSS feed (`feed.xml`), and machine-readable `llms.txt`.
- **Avoid:** Purple gradients, fake price/rating badges, aggressive CTA buttons, or cluttered ecommerce popups.
