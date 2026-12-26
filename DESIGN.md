# Products — Design System (`DESIGN.md`)

A calm, enduring "Buy It For Life" design system modeled after workshop manuals and heirloom product catalogs. Used across the GitHub README, SVG hero banners, and the searchable GitHub Pages site.

## 1. Visual Theme & Atmosphere
Grounded, practical, and built to last. **Products** curates 780+ durable physical items and brands—the visual language emphasizes clarity, restraint, and warm tactile neutrals over flashy ecommerce noise.

## 2. Color Palette & Roles

### Light Mode
- **Warm Stone** (`#F8F6F1`) — Page canvas background evoking heavy uncoated catalog paper.
- **Pure White** (`#FFFFFF`) — Product card and search bar surfaces.
- **Workshop Charcoal** (`#1C1917`) — Primary headings, product names, and strong contrast text.
- **Weathered Stone** (`#57534E`) — Descriptions, category counts, and secondary labels.
- **Stone Rule** (`#E7E5E4`) — 1px hairline borders and dividers.
- **Heritage Forest** (`#2F5D46`) — Primary accent for active filters, focus outlines, and interactive highlights.
- **Warm Brass** (`#B45309`) — Sparing secondary accent for origin/retailer badges and highlight markers.

### Dark Mode
- **Espresso Charcoal** (`#12110F`) — Page canvas background.
- **Dark Stone** (`#1C1917`) — Elevated card and input surfaces.
- **Warm Cream** (`#F5F5F4`) — Primary headings and product titles.
- **Warm Gray** (`#A8A29E`) — Descriptions and metadata.
- **Deep Stone Rule** (`#292524`) — Hairline borders.
- **Sage Accent** (`#6EE7B7`) — Primary interactive accent in dark mode.

## 3. Typography Rules
- **Display & Headings:** Clean sans-serif stack (`-apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif`), tight tracking (`-0.025em`), bold (`700`).
- **Body & Descriptions:** `14px–15px`, line-height `1.5`, crisp hierarchy between product title and description.
- **Metadata / Retailers / Origins:** Tabular monospace (`ui-monospace, SFMono-Regular, Menlo, monospace`) for clean alignment of counts and tags.

## 4. Component Stylings
- **Cards:** Subtly rounded (`12px`), 1px hairline border, clean domain/retailer badge, zero heavy drop shadows.
- **Filter Pills:** Pill-shaped (`9999px`) category and sub-category toggles.
- **SVG Hero Banners:** Dual light/dark variants (`assets/hero-light.svg`, `assets/hero-dark.svg`) loaded via `<picture>`.

## 5. Layout Principles & Anti-Patterns
- **8px spacing rhythm** across grids and padding.
- **Max width (`1120px`)** centered container with responsive 1/2/3-column card grid.
- **Avoid:** Purple gradients, fake price/rating badges, aggressive CTA buttons, or cluttered ecommerce popups.
