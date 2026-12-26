#!/usr/bin/env python3
"""Build a high-craft, searchable BIFL catalog site for Products from README.md."""
import json
import os
import re
from urllib.parse import urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site")
os.makedirs(OUT_DIR, exist_ok=True)


def clean_md_inline(s: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"\1", s)
    s = re.sub(r"\*([^*]+)\*", r"\1", s)
    s = re.sub(r"`([^`]+)`", r"\1", s)
    return s.strip()


def detect_retailer(host: str) -> str:
    if "amazon." in host:
        return "Amazon MX" if host.endswith(".mx") else "Amazon"
    if "homedepot.ca" in host:
        return "Home Depot CA"
    if "homedepot." in host:
        return "Home Depot"
    if "lowes." in host:
        return "Lowe's"
    if "walmart." in host:
        return "Walmart"
    if "costco." in host:
        return "Costco"
    if "target." in host:
        return "Target"
    if "harborfreight." in host:
        return "Harbor Freight"
    if "rei." in host:
        return "REI"
    if "wayfair." in host:
        return "Wayfair"
    return "Direct"


def parse_readme():
    path = os.path.join(ROOT, "README.md")
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()

    skip_h2 = {"resources", "contents", "featured categories"}
    categories = []
    items = []
    h2 = ""
    h3 = ""
    h4 = ""
    for line in lines:
        if line.startswith("## "):
            t = line[3:].strip()
            h2 = "" if t.lower() in skip_h2 else t
            h3 = ""
            h4 = ""
            if h2 and h2 not in categories:
                categories.append(h2)
        elif line.startswith("### "):
            h3 = line[4:].strip()
            h4 = ""
        elif line.startswith("#### "):
            h4 = line[5:].strip()
        elif h2:
            m = re.match(r"^\s*[-*+]\s+\[([^\]]+)\]\((https?://[^)]+)\)(.*)$", line)
            if not m:
                continue
            title = m.group(1).strip()
            url = m.group(2).strip()
            rest = m.group(3).strip()

            # Cleanly parse optional leading origin prefix like "(Portugal) — Description"
            origin = ""
            mo = re.match(r"^\(([^)]+)\)\s*[—–\-:]\s*(.*)$", rest)
            if mo:
                origin = mo.group(1).strip()
                desc = clean_md_inline(mo.group(2))
            else:
                desc = clean_md_inline(re.sub(r"^[—–\-:]\s*", "", rest))

            # Normalize kind label ("Companies" -> "Brands")
            kind = "Brands" if h3 == "Companies" else (h3 or "Products")
            host = urlparse(url).netloc.lower().removeprefix("www.")
            retailer = detect_retailer(host)

            items.append({
                "t": title,
                "u": url,
                "d": desc,
                "c": h2,
                "k": kind,
                "s": h4 if h4 != "Linked Picks" else "",
                "o": origin,
                "r": retailer,
                "h": host,
            })
    return categories, items


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="14" fill="#2F5D46"/>
  <rect x="14" y="14" width="36" height="36" rx="8" fill="none" stroke="#FFFFFF" stroke-width="3" opacity="0.9"/>
  <line x1="23" y1="32" x2="41" y2="32" stroke="#F59E0B" stroke-width="4" stroke-linecap="round"/>
  <line x1="32" y1="23" x2="32" y2="41" stroke="#F59E0B" stroke-width="4" stroke-linecap="round"/>
</svg>"""


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {
      const saved = localStorage.getItem("color-scheme");
      if (saved === "light" || saved === "dark") {
        document.querySelector('meta[name="color-scheme"]').content = saved;
      }
    } catch (_) {}
  </script>
  <title>Products — Buy It For Life Catalog</title>
  <meta name="description" content="Searchable buy-it-for-life catalog of 770+ durable physical products, heritage brands, and workshop tools across 20 categories.">
  <meta property="og:title" content="Products — Buy It For Life Catalog">
  <meta property="og:description" content="Curated durable gear, heirloom tools, and everyday essentials across 20 categories.">
  <meta property="og:type" content="website">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Fraunces:opsz,wght@9..144,600;9..144,700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#F6F3EC, #11100E);
      --surface: light-dark(#FFFFFF, #1C1917);
      --surface-2: light-dark(#EDE8DD, #26221E);
      --ink: light-dark(#1C1917, #F5F5F4);
      --muted: light-dark(#57534E, #A8A29E);
      --border: light-dark(#E3DDD1, #2E2925);
      --border-strong: light-dark(#CFC7B8, #44403C);
      --accent: light-dark(#2F5D46, #6EE7B7);
      --accent-soft: light-dark(#E4EFE9, rgba(110, 231, 183, 0.14));
      --accent-ink: light-dark(#FFFFFF, #052E16);
      --brass: light-dark(#B45309, #F59E0B);
      --brass-soft: light-dark(#FEF3C7, rgba(245, 158, 11, 0.14));
      --save: light-dark(#9F1239, #FB7185);
      --save-soft: light-dark(#FFE4E6, rgba(251, 113, 133, 0.14));
      --display: "Fraunces", Georgia, serif;
      --sans: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      --ease: cubic-bezier(0.23, 1, 0.32, 1);
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

    [hidden] { display: none !important; }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: var(--sans);
      background: var(--bg);
      color: var(--ink);
      line-height: 1.5;
      -webkit-font-smoothing: antialiased;
    }

    .wrap { max-width: 1240px; margin: 0 auto; padding: 0 20px; }

    header.site-header {
      padding: 30px 0 22px;
      border-bottom: 1px solid var(--border);
    }
    .header-row {
      display: flex;
      align-items: flex-end;
      justify-content: space-between;
      gap: 20px;
      flex-wrap: wrap;
    }
    .brand { display: flex; align-items: center; gap: 14px; }
    .brand-icon { width: 44px; height: 44px; border-radius: 12px; flex: none; }
    h1 {
      margin: 0;
      font-family: var(--display);
      font-size: clamp(1.8rem, 3.2vw, 2.5rem);
      font-weight: 700;
      letter-spacing: -0.025em;
      line-height: 1.05;
    }
    .subtitle {
      margin: 6px 0 0;
      color: var(--muted);
      font-size: 0.94rem;
      max-width: 58ch;
    }
    .header-actions { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }

    .btn {
      font: inherit;
      font-size: 0.82rem;
      font-weight: 600;
      padding: 8px 13px;
      border-radius: 9999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      cursor: pointer;
      text-decoration: none;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      white-space: nowrap;
      transition: border-color 140ms var(--ease), color 140ms var(--ease), background 140ms var(--ease), transform 120ms var(--ease);
    }
    .btn:hover, .btn:focus-visible { border-color: var(--accent); color: var(--accent); outline: none; }
    .btn:active { transform: scale(0.97); }
    .btn[aria-pressed="true"] { background: var(--accent-soft); border-color: var(--accent); color: var(--accent); }
    .btn-primary { background: var(--accent); color: var(--accent-ink); border-color: var(--accent); }
    .btn-primary:hover, .btn-primary:focus-visible { opacity: 0.92; color: var(--accent-ink); }
    .btn-ghost { background: transparent; border-color: transparent; color: var(--muted); padding: 6px 10px; }
    .btn-ghost:hover { color: var(--ink); background: var(--surface-2); border-color: transparent; }

    .metrics {
      display: flex;
      gap: 18px;
      flex-wrap: wrap;
      margin-top: 16px;
      font-family: var(--mono);
      font-size: 0.76rem;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .metrics strong { color: var(--ink); font-weight: 600; }

    /* Category Rail */
    .cat-rail-wrap { padding: 16px 0 4px; }
    .cat-rail {
      display: flex;
      gap: 8px;
      overflow-x: auto;
      scrollbar-width: none;
      padding-bottom: 6px;
    }
    .cat-rail::-webkit-scrollbar { display: none; }
    .cat-chip {
      flex: none;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      padding: 7px 13px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font: inherit;
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      transition: border-color 140ms var(--ease), background 140ms var(--ease), transform 120ms var(--ease);
    }
    .cat-chip:hover { border-color: var(--accent); transform: translateY(-1px); }
    .cat-chip[aria-pressed="true"] {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }
    .cat-chip .cnt {
      font-family: var(--mono);
      font-size: 0.7rem;
      color: var(--muted);
      font-weight: 500;
      font-variant-numeric: tabular-nums;
    }
    .cat-chip[aria-pressed="true"] .cnt { color: var(--accent); }

    /* Toolbar */
    .toolbar {
      position: sticky;
      top: 0;
      z-index: 20;
      background: color-mix(in srgb, var(--bg) 90%, transparent);
      backdrop-filter: blur(10px);
      border-bottom: 1px solid var(--border);
      padding: 12px 0;
      margin-top: 8px;
    }
    .toolbar-grid {
      display: grid;
      grid-template-columns: minmax(0, 1fr) auto auto auto auto auto;
      gap: 8px;
      align-items: center;
    }
    .search-box { position: relative; display: flex; align-items: center; }
    .search-icon { position: absolute; left: 13px; width: 16px; height: 16px; color: var(--muted); pointer-events: none; }
    .search-box input {
      width: 100%;
      font: inherit;
      font-size: 0.92rem;
      padding: 10px 44px 10px 38px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
    }
    .search-box input:focus { outline: 2px solid var(--accent); outline-offset: -1px; border-color: transparent; }
    .kbd {
      position: absolute;
      right: 10px;
      font-family: var(--mono);
      font-size: 0.72rem;
      color: var(--muted);
      border: 1px solid var(--border);
      border-radius: 5px;
      padding: 1px 6px;
      pointer-events: none;
    }
    select {
      font: inherit;
      font-size: 0.84rem;
      padding: 10px 10px;
      border-radius: 10px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      max-width: 195px;
    }
    select:focus-visible { outline: 2px solid var(--accent); outline-offset: -1px; }
    .view-toggle {
      display: inline-flex;
      border: 1px solid var(--border);
      border-radius: 10px;
      background: var(--surface);
      overflow: hidden;
    }
    .view-toggle button {
      font: inherit;
      font-size: 0.8rem;
      font-weight: 600;
      padding: 9px 11px;
      border: 0;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
    }
    .view-toggle button[aria-pressed="true"] { background: var(--accent-soft); color: var(--accent); }

    .meta-bar {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
      padding: 16px 0 12px;
      font-size: 0.84rem;
      color: var(--muted);
      font-variant-numeric: tabular-nums;
    }
    .meta-actions { display: flex; gap: 8px; align-items: center; }

    /* Cards */
    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 14px;
      padding-bottom: 24px;
    }
    .grid.list-view {
      grid-template-columns: 1fr;
      gap: 0;
      border: 1px solid var(--border);
      border-radius: 12px;
      background: var(--surface);
      overflow: hidden;
      margin-bottom: 24px;
      padding-bottom: 0;
    }
    article.card {
      position: relative;
      display: flex;
      flex-direction: column;
      gap: 10px;
      padding: 17px;
      border-radius: 12px;
      border: 1px solid var(--border);
      background: var(--surface);
      transition: border-color 140ms var(--ease), transform 140ms var(--ease);
    }
    article.card:hover { border-color: var(--accent); transform: translateY(-1px); }
    article.card:has(a.card-link:focus-visible) { outline: 2px solid var(--accent); outline-offset: 2px; }
    article.card a.card-link { color: inherit; text-decoration: none; }
    article.card a.card-link::after { content: ""; position: absolute; inset: 0; border-radius: 12px; }
    article.card a.card-link:focus-visible { outline: none; }
    article.card button { position: relative; z-index: 2; }

    .card-top { display: flex; align-items: flex-start; gap: 12px; }
    .favicon-wrap {
      width: 34px;
      height: 34px;
      border-radius: 9px;
      border: 1px solid var(--border);
      background: var(--surface-2);
      display: grid;
      place-items: center;
      flex: none;
      overflow: hidden;
      font-family: var(--display);
      font-weight: 700;
      font-size: 0.95rem;
      color: var(--accent);
    }
    .favicon-wrap img { width: 20px; height: 20px; object-fit: contain; display: block; }
    .card-title-group { min-width: 0; flex: 1; }
    .card h3 {
      margin: 0;
      font-family: var(--display);
      font-size: 1.03rem;
      font-weight: 600;
      letter-spacing: -0.015em;
      line-height: 1.25;
      color: var(--ink);
    }
    .card-sub {
      margin-top: 3px;
      font-family: var(--mono);
      font-size: 0.71rem;
      color: var(--muted);
      display: flex;
      gap: 6px;
      align-items: center;
      flex-wrap: wrap;
    }
    .card-tools { display: flex; gap: 2px; flex: none; }
    .icon-btn {
      width: 30px;
      height: 30px;
      border-radius: 8px;
      border: 0;
      background: transparent;
      color: var(--muted);
      cursor: pointer;
      display: grid;
      place-items: center;
      font-size: 0.95rem;
      transition: background 120ms var(--ease), color 120ms var(--ease), transform 120ms var(--ease);
    }
    .icon-btn:hover { background: var(--surface-2); color: var(--ink); }
    .icon-btn:active { transform: scale(0.92); }
    .icon-btn.saved { color: var(--save); background: var(--save-soft); }

    .card p.desc {
      margin: 0;
      font-size: 0.88rem;
      color: var(--muted);
      flex: 1;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
    .card-meta {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-wrap: wrap;
      font-family: var(--mono);
      font-size: 0.69rem;
      color: var(--muted);
    }
    .badge {
      padding: 2px 8px;
      border-radius: 9999px;
      font-weight: 500;
      white-space: nowrap;
      max-width: 190px;
      overflow: hidden;
      text-overflow: ellipsis;
    }
    .badge-cat { color: var(--accent); background: var(--accent-soft); }
    .badge-brass { color: var(--brass); background: var(--brass-soft); font-weight: 600; }
    .badge-outline { border: 1px solid var(--border); color: var(--muted); }

    /* List View */
    .grid.list-view article.card {
      border: 0;
      border-bottom: 1px solid var(--border);
      border-radius: 0;
      flex-direction: row;
      align-items: center;
      gap: 14px;
      padding: 11px 16px;
    }
    .grid.list-view article.card:last-child { border-bottom: 0; }
    .grid.list-view article.card:hover { transform: none; background: var(--surface-2); }
    .grid.list-view .card-top { min-width: 260px; max-width: 300px; align-items: center; }
    .grid.list-view p.desc { -webkit-line-clamp: 1; font-size: 0.84rem; }
    .grid.list-view .card-meta { flex: none; }

    .load-more { display: flex; justify-content: center; padding: 8px 0 44px; }
    .empty {
      grid-column: 1 / -1;
      text-align: center;
      padding: 56px 16px;
      border: 1px dashed var(--border-strong);
      border-radius: 12px;
      color: var(--muted);
    }

    dialog.spotlight-modal {
      width: min(92vw, 480px);
      padding: 0;
      border: 1px solid var(--border-strong);
      border-radius: 16px;
      background: var(--surface);
      color: var(--ink);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.25);
    }
    dialog::backdrop { background: rgba(28, 25, 23, 0.55); backdrop-filter: blur(4px); }
    .modal-body { padding: 22px; display: flex; flex-direction: column; gap: 14px; }
    .modal-eyebrow { font-family: var(--mono); font-size: 0.72rem; color: var(--brass); letter-spacing: 0.04em; }
    .modal-head { display: flex; align-items: center; gap: 14px; }
    .modal-head h2 { margin: 0; font-family: var(--display); font-size: 1.32rem; line-height: 1.2; }
    .modal-desc { margin: 0; color: var(--muted); font-size: 0.94rem; }
    .modal-actions { display: flex; gap: 8px; flex-wrap: wrap; padding-top: 6px; }

    .toast {
      position: fixed;
      bottom: 24px;
      left: 50%;
      transform: translateX(-50%) translateY(16px);
      padding: 9px 16px;
      border-radius: 9999px;
      background: var(--ink);
      color: var(--bg);
      font-size: 0.82rem;
      font-weight: 600;
      opacity: 0;
      pointer-events: none;
      transition: opacity 180ms var(--ease), transform 180ms var(--ease);
      z-index: 50;
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
    .to-top { position: fixed; right: 20px; bottom: 20px; z-index: 30; }

    footer.site-footer {
      border-top: 1px solid var(--border);
      padding: 24px 0 40px;
      font-size: 0.84rem;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }
    footer.site-footer a { color: var(--accent); text-decoration: none; }
    footer.site-footer a:hover { text-decoration: underline; }

    @media (max-width: 960px) {
      .toolbar-grid { grid-template-columns: 1fr 1fr; }
      .search-box { grid-column: 1 / -1; }
      select { max-width: none; width: 100%; }
      .grid.list-view article.card { flex-direction: column; align-items: stretch; gap: 8px; }
      .grid.list-view .card-top { max-width: none; }
    }
    @media (max-width: 640px) {
      header.site-header { padding: 18px 0 14px; }
      .brand-icon { width: 36px; height: 36px; }
      .subtitle { font-size: 0.88rem; }
      .metrics { margin-top: 10px; gap: 12px; }
      .kbd { display: none; }
      .search-box input { padding-right: 14px; }
      .grid { grid-template-columns: 1fr; }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { transition: none !important; scroll-behavior: auto !important; }
    }
  </style>
</head>
<body>
  <header class="site-header">
    <div class="wrap">
      <div class="header-row">
        <div class="brand">
          <img src="favicon.svg" alt="" class="brand-icon" width="44" height="44">
          <div>
            <h1>Products</h1>
            <p class="subtitle">Buy-it-for-life catalog of durable gear, heritage brands, and workshop tools—zero ads, instant local search.</p>
          </div>
        </div>
        <div class="header-actions">
          <button type="button" class="btn" id="saved-filter-btn" aria-pressed="false">Saved (0)</button>
          <button type="button" class="btn" id="surprise-btn">Surprise me</button>
          <button type="button" class="btn" id="theme-btn" aria-label="Toggle color scheme">Theme</button>
          <a class="btn btn-primary" href="https://github.com/aamirmanisa/Products" target="_blank" rel="noopener">GitHub</a>
        </div>
      </div>
      <div class="metrics" id="metrics"></div>
    </div>
  </header>

  <section class="cat-rail-wrap wrap" aria-label="Browse by category">
    <div class="cat-rail" id="cat-rail" role="group" aria-label="Filter by category"></div>
  </section>

  <div class="toolbar">
    <div class="wrap">
      <div class="toolbar-grid">
        <div class="search-box">
          <svg class="search-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>
          <input id="q" type="search" placeholder="Search products…" autocomplete="off" aria-label="Search catalog">
          <span class="kbd" aria-hidden="true">/</span>
        </div>
        <select id="kind-select" aria-label="Filter by type">
          <option value="">All types</option>
          <option value="Products">Products</option>
          <option value="Brands">Brands</option>
          <option value="Sites">Sites</option>
        </select>
        <select id="retailer-select" aria-label="Filter by retailer">
          <option value="">All retailers</option>
        </select>
        <select id="sub-select" aria-label="Filter by sub-category" hidden>
          <option value="">All sections</option>
        </select>
        <select id="sort-select" aria-label="Sort items">
          <option value="diverse">Sort: Curated mix</option>
          <option value="az">Sort: A → Z</option>
          <option value="za">Sort: Z → A</option>
          <option value="cat">Sort: Category</option>
        </select>
        <div class="view-toggle" role="group" aria-label="Layout view">
          <button type="button" id="view-grid" aria-pressed="true" title="Grid view">Grid</button>
          <button type="button" id="view-list" aria-pressed="false" title="Compact list view">List</button>
        </div>
      </div>
    </div>
  </div>

  <main class="wrap">
    <div class="meta-bar">
      <span id="count-label">Loading catalog…</span>
      <div class="meta-actions">
        <button type="button" class="btn" id="export-saved-btn" hidden>Copy saved as Markdown</button>
        <button type="button" class="btn" id="reset-btn" hidden>Reset filters</button>
      </div>
    </div>
    <section class="grid" id="grid" aria-live="polite"></section>
    <div class="load-more">
      <button type="button" class="btn" id="more-btn" hidden>Load more</button>
    </div>
  </main>

  <dialog class="spotlight-modal" id="surprise-modal" aria-labelledby="modal-title">
    <div class="modal-body">
      <div class="modal-eyebrow" id="modal-eyebrow">BIFL PICK</div>
      <div class="modal-head">
        <div class="favicon-wrap" id="modal-icon"></div>
        <div>
          <h2 id="modal-title"></h2>
          <div class="card-sub" id="modal-sub"></div>
        </div>
      </div>
      <p class="modal-desc" id="modal-desc"></p>
      <div class="modal-actions">
        <a class="btn btn-primary" id="modal-visit" target="_blank" rel="noopener noreferrer">View item ↗</a>
        <button type="button" class="btn" id="modal-save">Save</button>
        <button type="button" class="btn" id="modal-roll">Roll again</button>
        <button type="button" class="btn btn-ghost" id="modal-close">Close</button>
      </div>
    </div>
  </dialog>

  <button type="button" class="btn to-top" id="to-top-btn" hidden>↑ Top</button>
  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <footer class="wrap site-footer">
    <span>Built from <code>README.md</code> · Companion: <a href="https://aamirmanisa.github.io/onenomad/">One Nomad (Web Directory)</a></span>
    <span><a href="https://github.com/aamirmanisa/Products/blob/main/CONTRIBUTING.md">Contribute</a> · <a href="https://github.com/aamirmanisa/Products/blob/main/DESIGN.md">Design System</a></span>
  </footer>

  <script>
    const PAGE_SIZE = 60;
    const SAVED_KEY = "products-saved-v1";
    const VIEW_KEY = "products-view-v1";

    let allItems = [];
    let diverseItems = [];
    let categoriesList = [];
    let filtered = [];
    let shown = PAGE_SIZE;
    let activeCategory = "";
    let activeKind = "";
    let activeRetailer = "";
    let activeSub = "";
    let activeSort = "diverse";
    let onlySaved = false;
    let currentModalItem = null;
    let savedSet = new Set();

    try {
      const raw = JSON.parse(localStorage.getItem(SAVED_KEY) || "[]");
      if (Array.isArray(raw)) savedSet = new Set(raw);
    } catch (_) {}

    const metaScheme = document.querySelector('meta[name="color-scheme"]');
    const mqDark = window.matchMedia("(prefers-color-scheme: dark)");
    function renderedScheme() {
      return metaScheme.content === "light" || metaScheme.content === "dark"
        ? metaScheme.content : (mqDark.matches ? "dark" : "light");
    }
    function syncThemeLabel() {
      document.getElementById("theme-btn").textContent = renderedScheme() === "dark" ? "Light mode" : "Dark mode";
    }
    document.getElementById("theme-btn").addEventListener("click", () => {
      const target = renderedScheme() === "dark" ? "light" : "dark";
      const sys = mqDark.matches ? "dark" : "light";
      try {
        if (target === sys) {
          localStorage.removeItem("color-scheme");
          metaScheme.content = "light dark";
        } else {
          localStorage.setItem("color-scheme", target);
          metaScheme.content = target;
        }
      } catch (_) { metaScheme.content = target; }
      syncThemeLabel();
    });
    window.addEventListener("storage", (e) => {
      if (e.key === "color-scheme") {
        metaScheme.content = (e.newValue === "light" || e.newValue === "dark") ? e.newValue : "light dark";
        syncThemeLabel();
      }
    });
    mqDark.addEventListener("change", syncThemeLabel);
    syncThemeLabel();

    const qEl = document.getElementById("q");
    const kindSelect = document.getElementById("kind-select");
    const retailerSelect = document.getElementById("retailer-select");
    const subSelect = document.getElementById("sub-select");
    const sortSelect = document.getElementById("sort-select");
    const catRail = document.getElementById("cat-rail");
    const gridEl = document.getElementById("grid");
    const countEl = document.getElementById("count-label");
    const moreBtn = document.getElementById("more-btn");
    const resetBtn = document.getElementById("reset-btn");
    const savedFilterBtn = document.getElementById("saved-filter-btn");
    const exportSavedBtn = document.getElementById("export-saved-btn");
    const viewGridBtn = document.getElementById("view-grid");
    const viewListBtn = document.getElementById("view-list");
    const toastEl = document.getElementById("toast");
    const modal = document.getElementById("surprise-modal");

    let toastTimer;
    function showToast(msg) {
      toastEl.textContent = msg;
      toastEl.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => toastEl.classList.remove("show"), 1800);
    }

    function persistSaved() {
      try { localStorage.setItem(SAVED_KEY, JSON.stringify([...savedSet])); } catch (_) {}
      savedFilterBtn.textContent = `Saved (${savedSet.size})`;
    }

    function setView(mode) {
      const isList = mode === "list";
      gridEl.classList.toggle("list-view", isList);
      viewGridBtn.setAttribute("aria-pressed", String(!isList));
      viewListBtn.setAttribute("aria-pressed", String(isList));
      try { localStorage.setItem(VIEW_KEY, mode); } catch (_) {}
      syncURL();
    }

    function makeIcon(item, size = 34) {
      const wrap = document.createElement("div");
      wrap.className = "favicon-wrap";
      wrap.style.width = `${size}px`;
      wrap.style.height = `${size}px`;
      const initial = (item.t || "?").trim().charAt(0).toUpperCase();
      const img = document.createElement("img");
      img.src = `https://www.google.com/s2/favicons?domain=${encodeURIComponent(item.h)}&sz=64`;
      img.alt = "";
      img.loading = "lazy";
      img.decoding = "async";
      img.width = Math.round(size * 0.6);
      img.height = Math.round(size * 0.6);
      img.addEventListener("error", () => { wrap.textContent = initial; }, { once: true });
      wrap.appendChild(img);
      return wrap;
    }

    function roundRobinByCat(items) {
      const buckets = new Map();
      items.forEach((it) => {
        if (!buckets.has(it.c)) buckets.set(it.c, []);
        buckets.get(it.c).push(it);
      });
      const queues = [...buckets.values()];
      const out = [];
      let idx = 0;
      while (out.length < items.length) {
        let added = false;
        for (const q of queues) {
          if (idx < q.length) { out.push(q[idx]); added = true; }
        }
        if (!added) break;
        idx++;
      }
      return out;
    }

    function syncURL() {
      const p = new URLSearchParams();
      if (qEl.value.trim()) p.set("q", qEl.value.trim());
      if (activeCategory) p.set("cat", activeCategory);
      if (activeKind) p.set("type", activeKind);
      if (activeRetailer) p.set("retailer", activeRetailer);
      if (activeSub) p.set("sub", activeSub);
      if (activeSort !== "diverse") p.set("sort", activeSort);
      if (onlySaved) p.set("saved", "1");
      if (gridEl.classList.contains("list-view")) p.set("view", "list");
      const qs = p.toString();
      history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
    }

    function readURL() {
      const p = new URLSearchParams(location.search);
      if (p.get("q")) qEl.value = p.get("q");
      if (p.get("cat")) activeCategory = p.get("cat");
      if (p.get("type")) { activeKind = p.get("type"); kindSelect.value = activeKind; }
      if (p.get("retailer")) activeRetailer = p.get("retailer");
      if (p.get("sub")) activeSub = p.get("sub");
      if (p.get("sort")) { activeSort = p.get("sort"); sortSelect.value = activeSort; }
      if (p.get("saved") === "1") { onlySaved = true; savedFilterBtn.setAttribute("aria-pressed", "true"); }
      let v = p.get("view");
      if (!v) { try { v = localStorage.getItem(VIEW_KEY); } catch (_) {} }
      if (v === "list") setView("list");
    }

    function renderMetrics(cats, items) {
      const brands = items.filter((x) => x.k === "Brands").length;
      const direct = items.filter((x) => x.r === "Direct").length;
      const m = document.getElementById("metrics");
      m.replaceChildren();
      [
        [`${items.length.toLocaleString()}`, "linked picks"],
        [`${cats.length}`, "categories"],
        [`${brands}`, "heritage brands"],
        [`${direct}`, "direct brand links"],
      ].forEach(([num, lbl]) => {
        const s = document.createElement("span");
        const st = document.createElement("strong");
        st.textContent = num + " ";
        s.append(st, document.createTextNode(lbl));
        m.appendChild(s);
      });
    }

    function renderCats() {
      const counts = new Map();
      allItems.forEach((x) => counts.set(x.c, (counts.get(x.c) || 0) + 1));
      catRail.replaceChildren();
      [["", allItems.length], ...categoriesList.map((c) => [c, counts.get(c) || 0])].forEach(([cat, cnt]) => {
        const b = document.createElement("button");
        b.type = "button";
        b.className = "cat-chip";
        b.setAttribute("aria-pressed", String(cat === activeCategory));
        const name = document.createElement("span");
        name.textContent = cat || "All categories";
        const c = document.createElement("span");
        c.className = "cnt";
        c.textContent = cnt;
        b.append(name, c);
        b.addEventListener("click", () => {
          activeCategory = cat;
          activeSub = "";
          renderCats();
          populateSubs();
          applyFilter();
        });
        catRail.appendChild(b);
      });
    }

    function populateRetailers() {
      const counts = new Map();
      allItems.forEach((x) => counts.set(x.r, (counts.get(x.r) || 0) + 1));
      const rets = [...counts.entries()].sort((a, b) => b[1] - a[1]).map((x) => x[0]);
      retailerSelect.replaceChildren();
      const opt0 = document.createElement("option");
      opt0.value = "";
      opt0.textContent = "All retailers";
      retailerSelect.appendChild(opt0);
      rets.forEach((r) => {
        const opt = document.createElement("option");
        opt.value = r;
        opt.textContent = `${r} (${counts.get(r)})`;
        retailerSelect.appendChild(opt);
      });
      retailerSelect.value = rets.includes(activeRetailer) ? activeRetailer : "";
    }

    function populateSubs() {
      if (!activeCategory) { subSelect.hidden = true; activeSub = ""; return; }
      const subs = Array.from(new Set(allItems.filter((x) => x.c === activeCategory && x.s).map((x) => x.s))).sort();
      if (subs.length <= 1) { subSelect.hidden = true; activeSub = ""; return; }
      subSelect.replaceChildren();
      const opt0 = document.createElement("option");
      opt0.value = "";
      opt0.textContent = `All sections (${subs.length})`;
      subSelect.appendChild(opt0);
      subs.forEach((s) => {
        const opt = document.createElement("option");
        opt.value = s;
        opt.textContent = s;
        subSelect.appendChild(opt);
      });
      subSelect.value = subs.includes(activeSub) ? activeSub : "";
      subSelect.hidden = false;
    }

    function makeCard(item) {
      const art = document.createElement("article");
      art.className = "card";

      const top = document.createElement("div");
      top.className = "card-top";
      top.appendChild(makeIcon(item));

      const tg = document.createElement("div");
      tg.className = "card-title-group";
      const h3 = document.createElement("h3");
      const a = document.createElement("a");
      a.className = "card-link";
      a.href = item.u;
      a.target = "_blank";
      a.rel = "noopener noreferrer";
      a.textContent = item.t;
      h3.appendChild(a);
      const sub = document.createElement("div");
      sub.className = "card-sub";
      sub.textContent = item.o ? `${item.h} · ${item.o}` : item.h;
      tg.append(h3, sub);

      const tools = document.createElement("div");
      tools.className = "card-tools";
      const saveBtn = document.createElement("button");
      saveBtn.type = "button";
      const isSaved = savedSet.has(item.u);
      saveBtn.className = isSaved ? "icon-btn saved" : "icon-btn";
      saveBtn.title = isSaved ? "Remove saved item" : "Save item";
      saveBtn.setAttribute("aria-label", isSaved ? `Remove ${item.t}` : `Save ${item.t}`);
      saveBtn.textContent = isSaved ? "★" : "☆";
      saveBtn.addEventListener("click", (e) => {
        e.preventDefault();
        e.stopPropagation();
        if (savedSet.has(item.u)) { savedSet.delete(item.u); showToast("Removed from saved"); }
        else { savedSet.add(item.u); showToast("Saved item"); }
        persistSaved();
        if (onlySaved) applyFilter();
        else {
          const now = savedSet.has(item.u);
          saveBtn.className = now ? "icon-btn saved" : "icon-btn";
          saveBtn.textContent = now ? "★" : "☆";
        }
      });

      const copyBtn = document.createElement("button");
      copyBtn.type = "button";
      copyBtn.className = "icon-btn";
      copyBtn.title = "Copy link";
      copyBtn.setAttribute("aria-label", `Copy URL for ${item.t}`);
      copyBtn.textContent = "⧉";
      copyBtn.addEventListener("click", async (e) => {
        e.preventDefault();
        e.stopPropagation();
        try { await navigator.clipboard.writeText(item.u); showToast("Copied link"); }
        catch (_) { showToast(item.u); }
      });

      tools.append(saveBtn, copyBtn);
      top.append(tg, tools);

      const desc = document.createElement("p");
      desc.className = "desc";
      desc.textContent = item.d || item.s || item.c;

      const meta = document.createElement("div");
      meta.className = "card-meta";
      const catBadge = document.createElement("span");
      catBadge.className = "badge badge-cat";
      catBadge.textContent = item.s || item.c;
      meta.appendChild(catBadge);

      if (item.k === "Brands") {
        const b = document.createElement("span");
        b.className = "badge badge-brass";
        b.textContent = "Brand";
        meta.appendChild(b);
      } else {
        const rb = document.createElement("span");
        rb.className = "badge badge-outline";
        rb.textContent = item.r;
        meta.appendChild(rb);
      }

      art.append(top, desc, meta);
      return art;
    }

    function render(resetShown = false) {
      if (resetShown) shown = PAGE_SIZE;
      const slice = filtered.slice(0, shown);
      gridEl.replaceChildren();
      if (!slice.length) {
        const div = document.createElement("div");
        div.className = "empty";
        div.textContent = onlySaved && !savedSet.size
          ? "No saved items yet. Click ☆ on any product to build your wishlist."
          : "No matching items found. Try another search or reset filters.";
        gridEl.appendChild(div);
      } else {
        const frag = document.createDocumentFragment();
        slice.forEach((it) => frag.appendChild(makeCard(it)));
        gridEl.appendChild(frag);
      }
      countEl.textContent = `Showing ${slice.length.toLocaleString()} of ${filtered.length.toLocaleString()} items`;
      moreBtn.hidden = shown >= filtered.length;
      const hasFilter = Boolean(qEl.value.trim() || activeCategory || activeKind || activeRetailer || activeSub || onlySaved || activeSort !== "diverse");
      resetBtn.hidden = !hasFilter;
      exportSavedBtn.hidden = !(onlySaved && savedSet.size > 0);
    }

    function applyFilter() {
      const terms = qEl.value.trim().toLowerCase().split(/\s+/).filter(Boolean);
      const base = activeSort === "diverse" ? diverseItems : allItems;
      filtered = base.filter((item) => {
        if (onlySaved && !savedSet.has(item.u)) return false;
        if (activeCategory && item.c !== activeCategory) return false;
        if (activeKind && item.k !== activeKind) return false;
        if (activeRetailer && item.r !== activeRetailer) return false;
        if (activeSub && item.s !== activeSub) return false;
        if (!terms.length) return true;
        const hay = `${item.t} ${item.d} ${item.c} ${item.k} ${item.s} ${item.o} ${item.r} ${item.h}`.toLowerCase();
        return terms.every((t) => hay.includes(t));
      });
      if (activeSort === "az") filtered.sort((a, b) => a.t.localeCompare(b.t));
      else if (activeSort === "za") filtered.sort((a, b) => b.t.localeCompare(a.t));
      else if (activeSort === "cat") filtered.sort((a, b) => a.c.localeCompare(b.c) || a.t.localeCompare(b.t));
      syncURL();
      render(true);
    }

    function openSurprise() {
      const pool = filtered.length ? filtered : allItems;
      if (!pool.length) return;
      currentModalItem = pool[Math.floor(Math.random() * pool.length)];
      document.getElementById("modal-eyebrow").textContent = `${currentModalItem.c.toUpperCase()} · ${currentModalItem.r.toUpperCase()}`;
      document.getElementById("modal-title").textContent = currentModalItem.t;
      document.getElementById("modal-sub").textContent = currentModalItem.o ? `${currentModalItem.h} · ${currentModalItem.o}` : currentModalItem.h;
      document.getElementById("modal-desc").textContent = currentModalItem.d;
      document.getElementById("modal-visit").href = currentModalItem.u;
      const iconWrap = document.getElementById("modal-icon");
      iconWrap.replaceWith(Object.assign(makeIcon(currentModalItem, 44), { id: "modal-icon" }));
      document.getElementById("modal-save").textContent = savedSet.has(currentModalItem.u) ? "Saved ★" : "Save ☆";
      if (!modal.open) modal.showModal();
    }

    qEl.addEventListener("input", applyFilter);
    kindSelect.addEventListener("change", () => { activeKind = kindSelect.value; applyFilter(); });
    retailerSelect.addEventListener("change", () => { activeRetailer = retailerSelect.value; applyFilter(); });
    subSelect.addEventListener("change", () => { activeSub = subSelect.value; applyFilter(); });
    sortSelect.addEventListener("change", () => { activeSort = sortSelect.value; applyFilter(); });
    viewGridBtn.addEventListener("click", () => setView("grid"));
    viewListBtn.addEventListener("click", () => setView("list"));
    moreBtn.addEventListener("click", () => { shown += PAGE_SIZE; render(false); });
    savedFilterBtn.addEventListener("click", () => {
      onlySaved = !onlySaved;
      savedFilterBtn.setAttribute("aria-pressed", String(onlySaved));
      applyFilter();
    });
    exportSavedBtn.addEventListener("click", async () => {
      const md = allItems
        .filter((x) => savedSet.has(x.u))
        .map((x) => `- [${x.t}](${x.u}) — ${x.d}`)
        .join("\n");
      try { await navigator.clipboard.writeText(md); showToast(`Copied ${savedSet.size} items as Markdown`); }
      catch (_) { showToast("Clipboard blocked"); }
    });
    resetBtn.addEventListener("click", () => {
      qEl.value = "";
      activeCategory = "";
      activeKind = "";
      activeRetailer = "";
      activeSub = "";
      activeSort = "diverse";
      onlySaved = false;
      kindSelect.value = "";
      retailerSelect.value = "";
      sortSelect.value = "diverse";
      savedFilterBtn.setAttribute("aria-pressed", "false");
      renderCats();
      populateSubs();
      applyFilter();
    });
    document.getElementById("surprise-btn").addEventListener("click", openSurprise);
    document.getElementById("modal-roll").addEventListener("click", openSurprise);
    document.getElementById("modal-close").addEventListener("click", () => modal.close());
    document.getElementById("modal-save").addEventListener("click", () => {
      if (!currentModalItem) return;
      if (savedSet.has(currentModalItem.u)) savedSet.delete(currentModalItem.u);
      else savedSet.add(currentModalItem.u);
      persistSaved();
      document.getElementById("modal-save").textContent = savedSet.has(currentModalItem.u) ? "Saved ★" : "Save ☆";
      render(false);
    });
    modal.addEventListener("click", (e) => { if (e.target === modal) modal.close(); });

    const toTopBtn = document.getElementById("to-top-btn");
    window.addEventListener("scroll", () => { toTopBtn.hidden = window.scrollY < 600; }, { passive: true });
    toTopBtn.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

    document.addEventListener("keydown", (e) => {
      if (e.key === "/" && document.activeElement !== qEl && !e.metaKey && !e.ctrlKey && !modal.open) {
        e.preventDefault();
        qEl.focus();
      } else if (e.key === "Escape" && document.activeElement === qEl) {
        qEl.value = "";
        applyFilter();
        qEl.blur();
      }
    });

    fetch("data.json")
      .then((r) => r.json())
      .then((data) => {
        categoriesList = data.categories;
        allItems = data.items;
        diverseItems = roundRobinByCat(allItems);
        qEl.placeholder = window.innerWidth <= 640
          ? `Search ${allItems.length.toLocaleString()} items…`
          : `Search ${allItems.length.toLocaleString()} products, brands, or retailers…`;
        persistSaved();
        readURL();
        renderMetrics(categoriesList, allItems);
        renderCats();
        populateRetailers();
        populateSubs();
        applyFilter();
      })
      .catch(() => {
        countEl.textContent = "Failed to load catalog data.";
      });
  </script>
</body>
</html>
"""


def main():
    categories, items = parse_readme()
    with open(os.path.join(OUT_DIR, "data.json"), "w", encoding="utf-8") as f:
        json.dump({"categories": categories, "items": items}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(HTML)
    with open(os.path.join(OUT_DIR, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON_SVG)
    print(f"Built Products site: {len(items)} items across {len(categories)} categories -> {OUT_DIR}")


if __name__ == "__main__":
    main()
