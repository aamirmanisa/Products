#!/usr/bin/env python3
"""Build Swiss Curated v2 static BIFL catalog site for Products from README.md."""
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
            origin = ""
            mo = re.match(r"^\(([^)]+)\)\s*[—–\-:]\s*(.*)$", rest)
            if mo:
                origin = mo.group(1).strip()
                desc = clean_md_inline(mo.group(2))
            else:
                desc = clean_md_inline(re.sub(r"^[—–\-:]\s*", "", rest))
            kind = "Brands" if h3 == "Companies" else (h3 or "Products")
            host = urlparse(url).netloc.lower().removeprefix("www.")
            items.append({
                "id": f"pr-{len(items)}",
                "t": title,
                "u": url,
                "d": desc,
                "c": h2,
                "k": kind,
                "s": h4 if h4 != "Linked Picks" else "",
                "o": origin,
                "r": detect_retailer(host),
                "h": host,
            })
    return categories, items


FAVICON_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="32" fill="#1C1917"/>
  <line x1="20" y1="32" x2="44" y2="32" stroke="#F59E0B" stroke-width="5" stroke-linecap="round"/>
  <line x1="32" y1="20" x2="32" y2="44" stroke="#6EE7B7" stroke-width="5" stroke-linecap="round"/>
</svg>"""


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="color-scheme" content="light dark">
  <script>
    try {
      const s = localStorage.getItem("color-scheme");
      if (s === "light" || s === "dark") document.querySelector('meta[name="color-scheme"]').content = s;
    } catch (_) {}
  </script>
  <title>Products — Buy It For Life Catalog</title>
  <meta name="description" content="A Swiss-minimalist buy-it-for-life catalog of 770+ durable products, heritage brands, and workshop tools across 20 categories.">
  <meta property="og:title" content="Products — Buy It For Life Catalog">
  <meta property="og:description" content="Discover 770+ heirloom tools, durable gear, and everyday essentials.">
  <meta property="og:type" content="website">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <style>
    :root {
      color-scheme: light dark;
      --bg: light-dark(#FAF8F4, #0C0B0A);
      --surface: light-dark(#F2EFE8, #171513);
      --surface-2: light-dark(#E7E3D9, #221F1B);
      --ink: light-dark(#1C1917, #F5F5F4);
      --muted: light-dark(#5E5952, #A8A29E);
      --line: light-dark(#E3DFD6, #292524);
      --line-strong: light-dark(#CFC9BC, #3D3833);
      --inv-bg: light-dark(#1C1917, #F5F5F4);
      --inv-ink: light-dark(#FAF8F4, #1C1917);
      --accent: light-dark(#2F5D46, #6EE7B7);
      --accent-soft: light-dark(#E4EFE9, rgba(110, 231, 183, 0.14));
      --brass: light-dark(#B45309, #F59E0B);
      --brass-soft: light-dark(#FEF3C7, rgba(245, 158, 11, 0.16));
      --save: light-dark(#9F1239, #FB7185);
      --save-soft: light-dark(#FFE4E6, rgba(251, 113, 133, 0.16));
      --font: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: "JetBrains Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      --ease: cubic-bezier(0.23, 1, 0.32, 1);
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

    [hidden] { display: none !important; }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font); line-height: 1.45; -webkit-font-smoothing: antialiased; }

    .nav {
      position: sticky; top: 0; z-index: 30;
      display: grid; grid-template-columns: 1fr auto 1fr; align-items: center; gap: 12px;
      padding: 12px 24px;
      background: color-mix(in srgb, var(--bg) 88%, transparent);
      backdrop-filter: blur(14px);
      border-bottom: 1px solid var(--line);
    }
    .nav-left { display: flex; align-items: center; gap: 4px; }
    .nav-right { display: flex; align-items: center; justify-content: flex-end; gap: 6px; }
    .brand-mark { width: 32px; height: 32px; border-radius: 99px; margin-right: 6px; flex: none; display: block; }
    .npill {
      font: inherit; font-size: 13px; font-weight: 500; padding: 7px 12px; border-radius: 99px; border: 0;
      background: transparent; color: var(--muted); cursor: pointer; text-decoration: none; white-space: nowrap;
      transition: background 140ms var(--ease), color 140ms var(--ease), transform 100ms var(--ease);
    }
    .npill:hover { color: var(--ink); background: var(--surface); }
    .npill:active { transform: scale(0.97); }
    .npill.active { background: var(--surface-2); color: var(--ink); font-weight: 600; }

    .cmd-trig {
      display: inline-flex; align-items: center; justify-content: space-between; gap: 18px; min-width: 240px;
      padding: 7px 10px 7px 15px; border-radius: 99px; border: 1px solid var(--line);
      background: var(--surface); color: var(--muted); font: inherit; font-size: 13px; cursor: pointer;
    }
    .cmd-trig:hover { border-color: var(--line-strong); color: var(--ink); }
    .kbd { font-family: var(--mono); font-size: 11px; padding: 2px 6px; border-radius: 6px; border: 1px solid var(--line); background: var(--bg); color: var(--muted); }
    .cta {
      border: 0; background: var(--inv-bg); color: var(--inv-ink); font: inherit; font-size: 13px; font-weight: 600;
      padding: 7px 14px; border-radius: 99px; cursor: pointer; text-decoration: none; white-space: nowrap;
      display: inline-flex; align-items: center; gap: 6px; transition: opacity 140ms var(--ease), transform 100ms var(--ease);
    }
    .cta:hover { opacity: 0.88; }
    .cta:active { transform: scale(0.97); }

    .hero { max-width: 820px; margin: 0 auto; padding: 52px 20px 28px; text-align: center; }
    .hero h1 { margin: 0; font-size: clamp(2.25rem, 5.2vw, 3.7rem); font-weight: 700; letter-spacing: -0.045em; line-height: 1.04; }
    .hero p { margin: 14px auto 26px; color: var(--muted); font-size: 16px; max-width: 540px; }
    .prompt-bar {
      display: flex; align-items: center; gap: 8px; max-width: 600px; margin: 0 auto;
      padding: 7px 7px 7px 20px; border-radius: 99px; border: 1px solid var(--line);
      background: var(--surface); box-shadow: 0 6px 24px rgba(0, 0, 0, 0.04);
    }
    .prompt-bar:focus-within { border-color: var(--line-strong); box-shadow: 0 8px 28px rgba(0, 0, 0, 0.08); }
    .prompt-bar input { flex: 1; min-width: 0; border: 0; background: transparent; color: var(--ink); font: inherit; font-size: 15px; outline: none; }
    .clear-x { border: 0; background: transparent; color: var(--muted); cursor: pointer; width: 28px; height: 28px; border-radius: 99px; font-size: 14px; }
    .clear-x:hover { background: var(--surface-2); color: var(--ink); }
    .submit-arrow { width: 38px; height: 38px; border-radius: 99px; border: 0; background: var(--inv-bg); color: var(--inv-ink); font-size: 18px; cursor: pointer; flex: none; display: grid; place-items: center; }
    .suggestions { display: flex; justify-content: center; gap: 6px; flex-wrap: wrap; margin-top: 14px; }
    .sug { font: inherit; font-size: 12px; font-weight: 500; padding: 5px 11px; border-radius: 99px; border: 1px solid var(--line); background: transparent; color: var(--muted); cursor: pointer; }
    .sug:hover { border-color: var(--line-strong); color: var(--ink); background: var(--surface); }

    .shell { max-width: 1380px; margin: 0 auto; padding: 0 24px; }
    .collections-sec { padding-top: 14px; padding-bottom: 60px; }
    .col-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; margin-top: 16px; }
    .col-card {
      text-align: left; border: 1px solid var(--line); background: var(--surface); border-radius: 16px; padding: 20px;
      cursor: pointer; color: inherit; font: inherit; display: flex; flex-direction: column; gap: 8px;
      transition: border-color 140ms var(--ease), transform 140ms var(--ease);
    }
    .col-card:hover { border-color: var(--accent); transform: translateY(-2px); }
    .col-card h3 { margin: 0; font-size: 17px; font-weight: 700; letter-spacing: -0.02em; }
    .col-card p { margin: 0; font-size: 13px; color: var(--muted); }
    .col-count { font-family: var(--mono); font-size: 11px; color: var(--brass); font-weight: 600; }

    .toolbar { max-width: 1380px; margin: 0 auto; padding: 12px 24px 14px; display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
    .pills { display: flex; gap: 6px; overflow-x: auto; scrollbar-width: none; flex: 1; min-width: 180px; padding-right: 28px; mask-image: linear-gradient(to right, #000 92%, transparent); }
    .pills::-webkit-scrollbar { display: none; }
    .cpill {
      flex: none; font: inherit; font-size: 13px; font-weight: 500; padding: 7px 13px; border-radius: 99px; border: 0;
      background: var(--surface); color: var(--muted); cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
    }
    .cpill:hover { color: var(--ink); background: var(--surface-2); }
    .cpill.active { background: var(--inv-bg); color: var(--inv-ink); }
    .cpill .cnt { font-family: var(--mono); font-size: 11px; opacity: 0.65; }
    .bar-right { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--muted); font-variant-numeric: tabular-nums; }
    .seg { display: inline-flex; background: var(--surface); padding: 3px; border-radius: 99px; border: 1px solid var(--line); }
    .seg button { border: 0; background: transparent; color: var(--muted); font: inherit; font-size: 12px; font-weight: 600; padding: 5px 10px; border-radius: 99px; cursor: pointer; }
    .seg button.active { background: var(--bg); color: var(--ink); box-shadow: 0 1px 2px rgba(0,0,0,0.08); }

    .refine { max-width: 1380px; margin: 0 auto 14px; padding: 0 24px; }
    .refine-inner { padding: 14px 18px; border-radius: 16px; border: 1px solid var(--line); background: var(--surface); display: flex; gap: 14px; flex-wrap: wrap; align-items: center; }
    .refine-inner label { font-size: 12px; font-weight: 600; color: var(--muted); display: inline-flex; align-items: center; gap: 7px; }
    .refine-inner select { font: inherit; font-size: 13px; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--line); background: var(--bg); color: var(--ink); max-width: 210px; }

    .grid-wrap { max-width: 1380px; margin: 0 auto; padding: 0 24px 36px; }
    .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
    .grid.cols2 { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
    .grid.cols2 article.card { aspect-ratio: auto; min-height: 230px; }
    .grid.list-view { grid-template-columns: 1fr; gap: 0; border: 1px solid var(--line); border-radius: 16px; overflow: hidden; background: var(--surface); }

    article.card {
      position: relative; aspect-ratio: 16 / 10; border-radius: 16px; overflow: hidden;
      border: 1px solid var(--line); background: var(--surface); padding: 20px;
      display: flex; flex-direction: column; justify-content: space-between; cursor: pointer;
      transition: transform 180ms var(--ease), border-color 180ms var(--ease);
    }
    article.card:hover { transform: translateY(-2px); border-color: var(--line-strong); }
    article.card:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .card-glow { position: absolute; inset: 0; opacity: 0.13; pointer-events: none; }
    .card-head { position: relative; display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
    .fav { width: 38px; height: 38px; border-radius: 11px; background: var(--bg); border: 1px solid var(--line); display: grid; place-items: center; font-weight: 700; font-size: 14px; color: var(--accent); overflow: hidden; flex: none; }
    .fav img { width: 22px; height: 22px; object-fit: contain; display: block; }
    .card-actions { display: flex; gap: 6px; opacity: 0; transform: translateY(-4px); transition: 150ms var(--ease); }
    article.card:hover .card-actions, article.card:focus-within .card-actions, article.card.is-saved .card-actions { opacity: 1; transform: none; }
    .fab { width: 32px; height: 32px; border-radius: 99px; border: 1px solid var(--line); background: var(--bg); color: var(--ink); cursor: pointer; display: grid; place-items: center; font-size: 13px; text-decoration: none; }
    .fab:hover { border-color: var(--line-strong); transform: scale(1.06); }
    .fab.saved { background: var(--save-soft); border-color: var(--save); color: var(--save); }
    .card-body { position: relative; margin-top: auto; padding-top: 12px; }
    .card-title { margin: 0 0 6px; font-size: 18px; font-weight: 700; letter-spacing: -0.02em; line-height: 1.2; }
    .card-desc { margin: 0; font-size: 13px; color: var(--muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .card-meta { position: relative; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-top: 14px; }
    .pill-tag { background: var(--bg); border: 1px solid var(--line); padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 170px; }
    .pill-brass { background: var(--brass-soft); color: var(--brass); border: 0; }
    .pill-accent { background: var(--accent-soft); color: var(--accent); border: 0; }
    .domain { margin-left: auto; font-family: var(--mono); font-size: 11px; color: var(--muted); }

    .grid.list-view article.card { aspect-ratio: auto; border: 0; border-bottom: 1px solid var(--line); border-radius: 0; padding: 12px 18px; flex-direction: row; align-items: center; gap: 14px; }
    .grid.list-view article.card:last-child { border-bottom: 0; }
    .grid.list-view article.card:hover { transform: none; background: var(--surface-2); }
    .grid.list-view .card-glow { display: none; }
    .grid.list-view .card-head { display: contents; }
    .grid.list-view .fav { order: 0; }
    .grid.list-view .card-actions { opacity: 1; transform: none; order: 3; margin-left: 8px; flex: none; }
    .grid.list-view .card-body { order: 1; margin-top: 0; padding-top: 0; flex: 1; min-width: 0; display: flex; gap: 14px; align-items: center; }
    .grid.list-view .card-title { margin: 0; font-size: 14.5px; min-width: 210px; max-width: 260px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .grid.list-view .card-desc { -webkit-line-clamp: 1; flex: 1; }
    .grid.list-view .card-meta { order: 2; margin-top: 0; flex: none; }
    .grid.list-view .domain { display: none; }

    .load-wrap { display: flex; justify-content: center; padding: 16px 0 40px; gap: 10px; }
    .empty { grid-column: 1 / -1; text-align: center; padding: 64px 20px; border: 1px dashed var(--line-strong); border-radius: 16px; color: var(--muted); }

    footer.site-footer { border-top: 1px solid var(--line); padding: 28px 24px 0; max-width: 1380px; margin: 0 auto; overflow: hidden; }
    .foot-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 13px; color: var(--muted); }
    .foot-row a { color: var(--ink); text-decoration: none; font-weight: 500; }
    .foot-row a:hover { color: var(--accent); }
    .ghost-word { font-size: clamp(3.5rem, 15vw, 13rem); font-weight: 700; letter-spacing: -0.055em; line-height: 0.8; text-align: center; color: var(--ink); opacity: 0.045; user-select: none; margin-top: 24px; pointer-events: none; }

    dialog { border: 1px solid var(--line-strong); border-radius: 20px; background: var(--bg); color: var(--ink); padding: 0; width: min(92vw, 680px); box-shadow: 0 32px 80px rgba(0,0,0,0.32); }
    dialog::backdrop { background: rgba(0,0,0,0.5); backdrop-filter: blur(6px); }
    dialog.cmd { width: min(92vw, 600px); }
    .cmd-input { width: 100%; border: 0; border-bottom: 1px solid var(--line); background: transparent; color: var(--ink); font: inherit; font-size: 16px; padding: 16px 20px; outline: none; }
    .cmd-list { max-height: 390px; overflow: auto; padding: 8px; }
    .cmd-item { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 11px; cursor: pointer; color: inherit; border: 0; background: transparent; width: 100%; text-align: left; font: inherit; }
    .cmd-item:hover, .cmd-item.sel { background: var(--surface); }
    .cmd-foot { padding: 10px 16px; border-top: 1px solid var(--line); font-family: var(--mono); font-size: 11px; color: var(--muted); display: flex; gap: 14px; }
    .m-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line); gap: 8px; flex-wrap: wrap; }
    .m-body { padding: 22px; }
    .m-tabs { display: flex; gap: 6px; margin-bottom: 16px; }
    .m-pre { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 14px; font-family: var(--mono); font-size: 12px; overflow: auto; white-space: pre-wrap; margin: 0 0 12px; }
    .kv { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px; margin-top: 18px; }
    .kv-cell { padding: 10px 12px; border-radius: 11px; border: 1px solid var(--line); background: var(--surface); min-width: 0; }
    .kv-cell span { display: block; font-family: var(--mono); font-size: 10px; color: var(--muted); margin-bottom: 3px; }
    .kv-cell strong { display: block; font-size: 13px; overflow-wrap: anywhere; word-break: break-word; }
    .field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; font-size: 13px; font-weight: 600; }
    .field input, .field textarea { font: inherit; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--line); background: var(--surface); color: var(--ink); }
    .field-err { font-size: 12px; color: var(--save); margin-top: -6px; margin-bottom: 10px; }

    .toast { position: fixed; bottom: 24px; left: 50%; transform: translateX(-50%) translateY(14px); padding: 9px 16px; border-radius: 99px; background: var(--inv-bg); color: var(--inv-ink); font-size: 13px; font-weight: 600; opacity: 0; pointer-events: none; transition: 180ms var(--ease); z-index: 60; }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
    .mobile-search { display: none; }

    @media (max-width: 980px) {
      .nav { grid-template-columns: auto 1fr auto; padding: 10px 16px; }
      .cmd-trig { min-width: 0; width: 100%; max-width: 300px; justify-self: center; }
      .grid, .grid.cols2, .col-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    }
    @media (max-width: 680px) {
      .nav { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; gap: 6px; overflow: hidden; }
      .nav-left { gap: 4px; min-width: 0; overflow-x: auto; scrollbar-width: none; }
      .nav-left::-webkit-scrollbar { display: none; }
      .nav-right { gap: 4px; flex: none; }
      .nav .npill { padding: 6px 9px; font-size: 12px; }
      .cmd-trig, .nav-left a[href*="onenomad"], #submitNavBtn, #surpriseBtn, #col2, #col3 { display: none; }
      .hero { padding: 30px 16px 18px; }
      .hero p { font-size: 14px; margin: 10px auto 18px; }
      .suggestions { display: none; }
      .toolbar, .grid-wrap, .refine, .shell { padding-left: 16px; padding-right: 16px; }
      .grid, .grid.cols2, .col-grid { grid-template-columns: 1fr; }
      article.card { aspect-ratio: auto; min-height: 180px; }
      .card-actions { opacity: 1; transform: none; }
      .mobile-search {
        display: flex; position: fixed; bottom: 14px; left: 16px; right: 16px; z-index: 35;
        align-items: center; justify-content: space-between; padding: 12px 18px; border-radius: 99px;
        background: color-mix(in srgb, var(--surface) 88%, transparent); backdrop-filter: blur(14px);
        border: 1px solid var(--line-strong); box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        color: var(--muted); font: inherit; font-size: 14px; cursor: pointer;
      }
      footer.site-footer { padding-bottom: 72px; }
    }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { transition: none !important; scroll-behavior: auto !important; } }
  </style>
</head>
<body>
  <nav class="nav" aria-label="Primary">
    <div class="nav-left">
      <img src="favicon.svg" alt="Products" class="brand-mark" width="32" height="32">
      <button type="button" class="npill active" data-view-tab="catalog">Catalog</button>
      <button type="button" class="npill" data-view-tab="collections">Collections</button>
      <button type="button" class="npill" data-view-tab="saved" id="savedNav">Saved (0)</button>
      <a class="npill" href="https://aamirmanisa.github.io/onenomad/">One Nomad ↗</a>
    </div>
    <button type="button" class="cmd-trig" id="cmdBtn"><span>Search BIFL catalog…</span><kbd class="kbd">⌘K</kbd></button>
    <div class="nav-right">
      <button type="button" class="npill" id="themeBtn" aria-label="Toggle color scheme" title="Toggle theme"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg></button>
      <button type="button" class="npill" id="submitNavBtn">+ Submit</button>
      <button type="button" class="cta" id="surpriseBtn">Random</button>
    </div>
  </nav>

  <section class="hero" id="heroSec">
    <h1>Built to last a lifetime.</h1>
    <p id="heroSub">Loading buy-it-for-life gear, heritage brands, and workshop tools…</p>
    <form class="prompt-bar" id="heroForm">
      <input id="heroQ" type="search" placeholder="Search products, brands, or origins…" autocomplete="off" aria-label="Search catalog">
      <button type="button" class="clear-x" id="clearQ" hidden aria-label="Clear search">✕</button>
      <button type="submit" class="submit-arrow" aria-label="Search">→</button>
    </form>
    <div class="suggestions">
      <button type="button" class="sug" data-q="cast iron">Cast iron</button>
      <button type="button" class="sug" data-q="Japan">Made in Japan</button>
      <button type="button" class="sug" data-q="Knipex">Knipex</button>
      <button type="button" class="sug" data-q="coffee">Coffee</button>
      <button type="button" class="sug" data-q="carry-on">Carry-on</button>
    </div>
  </section>

  <section class="shell collections-sec" id="collectionsSec" hidden>
    <h2 style="margin:8px 0 4px;font-size:24px;letter-spacing:-0.03em">Curated BIFL Collections</h2>
    <p style="margin:0;color:var(--muted);font-size:14px">Quick-jump shelves across the catalog.</p>
    <div class="col-grid" id="colGrid"></div>
  </section>

  <div id="dirWrap">
    <div class="toolbar">
      <div class="pills" id="catPills" role="group" aria-label="Filter by category"></div>
      <div class="bar-right">
        <span id="countTxt">0 items</span>
        <button type="button" class="npill" id="exportSavedBtn" hidden>Copy saved MD</button>
        <div class="seg" role="group" aria-label="Grid density">
          <button type="button" id="col2">2 col</button>
          <button type="button" id="col3" class="active">3 col</button>
          <button type="button" id="colList">List</button>
        </div>
        <button type="button" class="npill" id="refineBtn">Filters</button>
      </div>
    </div>

    <div class="refine" id="refinePanel" hidden>
      <div class="refine-inner">
        <label>Type
          <select id="kindSelect">
            <option value="">All types</option>
            <option value="Products">Products</option>
            <option value="Brands">Brands</option>
            <option value="Sites">Sites</option>
          </select>
        </label>
        <label>Retailer <select id="retailerSelect"><option value="">All retailers</option></select></label>
        <label id="subWrap" hidden>Section <select id="subSelect"><option value="">All sections</option></select></label>
        <label>Sort
          <select id="sortSelect">
            <option value="diverse">Curated mix</option>
            <option value="az">A → Z</option>
            <option value="za">Z → A</option>
            <option value="cat">Category</option>
          </select>
        </label>
        <button type="button" class="npill" id="resetBtn" hidden>Reset filters</button>
      </div>
    </div>

    <main class="grid-wrap">
      <div class="grid" id="grid" aria-live="polite"></div>
      <div class="load-wrap"><button type="button" class="cta" id="moreBtn" hidden>Show more</button></div>
    </main>
  </div>

  <footer class="site-footer">
    <div class="foot-row">
      <span>Built directly from <code>README.md</code> · Zero ads, zero affiliate links.</span>
      <div style="display:flex;gap:14px;flex-wrap:wrap">
        <a href="https://aamirmanisa.github.io/onenomad/">One Nomad</a>
        <a href="https://github.com/aamirmanisa/Products">GitHub</a>
        <a href="https://github.com/aamirmanisa/Products/blob/main/CONTRIBUTING.md">Contributing</a>
        <a href="https://github.com/aamirmanisa/Products/blob/main/DESIGN.md">DESIGN.md</a>
      </div>
    </div>
    <div class="ghost-word" aria-hidden="true">Products</div>
  </footer>

  <button type="button" class="mobile-search" id="mobileCmd"><span>Search Products…</span><kbd class="kbd">⌘K</kbd></button>

  <dialog class="cmd" id="cmdModal" aria-label="Quick search">
    <input class="cmd-input" id="cmdInput" placeholder="Jump to any product, brand, or category…" autocomplete="off">
    <div class="cmd-list" id="cmdList"></div>
    <div class="cmd-foot"><span>↑↓ navigate</span><span>↵ open</span><span>esc close</span></div>
  </dialog>

  <dialog id="detailModal" aria-labelledby="dTitle">
    <div class="m-head">
      <div style="display:flex;gap:6px"><button type="button" class="npill" id="prevBtn">← Prev</button><button type="button" class="npill" id="nextBtn">Next →</button></div>
      <div style="display:flex;gap:6px"><button type="button" class="npill" id="dSave">Save</button><a class="cta" id="dVisit" target="_blank" rel="noopener noreferrer">View item ↗</a><button type="button" class="npill" id="dClose" aria-label="Close">✕</button></div>
    </div>
    <div class="m-body">
      <div class="m-tabs">
        <button type="button" class="npill active" data-tab="overview">Overview</button>
        <button type="button" class="npill" data-tab="md">Markdown</button>
        <button type="button" class="npill" data-tab="json">JSON</button>
      </div>
      <div id="tabContent"></div>
    </div>
  </dialog>

  <dialog id="submitModal" aria-labelledby="subTitle">
    <div class="m-head"><strong id="subTitle">Submit a BIFL product</strong><button type="button" class="npill" id="subClose" aria-label="Close">✕</button></div>
    <form class="m-body" id="subForm">
      <label class="field">Product or Brand Name<input name="title" required placeholder="e.g. Lodge 12-Inch Cast Iron Skillet"></label>
      <label class="field">Direct URL (HTTPS)<input name="url" type="url" required placeholder="https://www.lodgecastiron.com/..."></label>
      <div class="field-err" id="subErr" hidden></div>
      <label class="field">Category<input name="cat" required placeholder="e.g. Kitchen"></label>
      <label class="field">Why it lasts<textarea name="desc" rows="2" required placeholder="Short description of durability and build."></textarea></label>
      <div style="display:flex;gap:8px;justify-content:flex-end;flex-wrap:wrap">
        <button type="button" class="npill" id="subCopyMd">Copy Markdown</button>
        <button type="submit" class="cta">Open GitHub Issue ↗</button>
      </div>
    </form>
  </dialog>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <script>
    const PAGE_SIZE = 60;
    const SAVED_KEY = "products-saved-v1";
    const GLOW = ["#2F5D46","#B45309","#44403C","#0F766E","#7C2D12","#1D4ED8"];
    const COLLECTIONS = [
      { title: "Kitchen Heirlooms", desc: "Cast iron, Japanese knives, espresso, and rice cookers.", apply: () => { activeCat = "Kitchen"; } },
      { title: "Heritage Brands", desc: "79 enduring companies across apparel, kitchen, home, and tools.", apply: () => { activeKind = "Brands"; document.getElementById("kindSelect").value = "Brands"; } },
      { title: "Workshop & Tools", desc: "Knipex, Wera, Milwaukee, Mitutoyo, and shop essentials.", apply: () => { activeCat = "Tools"; } },
      { title: "Direct from Brand", desc: "Skip marketplaces and buy straight from the maker.", apply: () => { activeRetailer = "Direct"; document.getElementById("retailerSelect").value = "Direct"; } },
      { title: "Home & Clean Air", desc: "Vacuums, purifiers, lighting, plumbing, and fasteners.", apply: () => { activeCat = "Home"; } },
      { title: "Travel Light", desc: "Durable spinners, backpacks, adapters, and organizers.", apply: () => { activeCat = "Travel"; } },
    ];

    let allItems = [], diverseItems = [], categories = [], filtered = [], shown = PAGE_SIZE;
    let viewTab = "catalog", activeCat = "", activeKind = "", activeRetailer = "", activeSub = "", activeSort = "diverse", activeQ = "";
    let savedSet = new Set(), curIdx = 0, curTab = "overview", cmdSel = 0, cmdResults = [];
    try { const r = JSON.parse(localStorage.getItem(SAVED_KEY)||"[]"); if (Array.isArray(r)) savedSet = new Set(r); } catch (_) {}

    const meta = document.querySelector('meta[name="color-scheme"]');
    const mq = matchMedia("(prefers-color-scheme: dark)");
    document.getElementById("themeBtn").addEventListener("click", () => {
      const dark = meta.content === "dark" || (meta.content === "light dark" && mq.matches);
      const target = dark ? "light" : "dark";
      meta.content = target;
      try { localStorage.setItem("color-scheme", target); } catch (_) {}
      toast(target === "dark" ? "Dark mode" : "Light mode");
    });

    const toastEl = document.getElementById("toast");
    let toastT;
    const toast = (m) => { toastEl.textContent = m; toastEl.classList.add("show"); clearTimeout(toastT); toastT = setTimeout(() => toastEl.classList.remove("show"), 1800); };
    const colorOf = (s) => GLOW[[...s].reduce((a, c) => a + c.charCodeAt(0), 0) % GLOW.length];
    const savePersist = () => {
      try { localStorage.setItem(SAVED_KEY, JSON.stringify([...savedSet])); } catch (_) {}
      document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
    };

    function makeFav(it, size = 38) {
      const d = document.createElement("div"); d.className = "fav";
      d.style.width = d.style.height = `${size}px`;
      const img = document.createElement("img");
      img.src = `https://www.google.com/s2/favicons?domain=${encodeURIComponent(it.h)}&sz=64`;
      img.alt = ""; img.loading = "lazy"; img.decoding = "async";
      img.addEventListener("error", () => { d.textContent = (it.t || "?")[0].toUpperCase(); }, { once: true });
      d.appendChild(img);
      return d;
    }

    function roundRobin(items) {
      const b = new Map();
      items.forEach(x => { if (!b.has(x.c)) b.set(x.c, []); b.get(x.c).push(x); });
      const qs = [...b.values()], out = []; let i = 0;
      while (out.length < items.length) {
        let any = false;
        for (const q of qs) { if (i < q.length) { out.push(q[i]); any = true; } }
        if (!any) break; i++;
      }
      return out;
    }

    function syncURL() {
      const p = new URLSearchParams();
      if (activeQ) p.set("q", activeQ);
      if (activeCat) p.set("cat", activeCat);
      if (activeKind) p.set("type", activeKind);
      if (activeRetailer) p.set("retailer", activeRetailer);
      if (activeSub) p.set("sub", activeSub);
      if (activeSort !== "diverse") p.set("sort", activeSort);
      if (viewTab !== "catalog") p.set("view", viewTab);
      const qs = p.toString();
      history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
    }

    function readURL() {
      const p = new URLSearchParams(location.search);
      if (p.get("q")) { activeQ = p.get("q"); document.getElementById("heroQ").value = activeQ; }
      if (p.get("cat")) activeCat = p.get("cat");
      if (p.get("type")) { activeKind = p.get("type"); document.getElementById("kindSelect").value = activeKind; }
      if (p.get("retailer")) activeRetailer = p.get("retailer");
      if (p.get("sub")) activeSub = p.get("sub");
      if (p.get("sort")) { activeSort = p.get("sort"); document.getElementById("sortSelect").value = activeSort; }
      if (p.get("view") === "saved" || p.get("view") === "collections") viewTab = p.get("view");
    }

    function renderCats() {
      const counts = new Map();
      allItems.forEach(x => counts.set(x.c, (counts.get(x.c)||0)+1));
      const el = document.getElementById("catPills"); el.replaceChildren();
      [["", allItems.length], ...categories.map(c => [c, counts.get(c)||0])].forEach(([cat, cnt]) => {
        const b = document.createElement("button"); b.type = "button";
        b.className = "cpill" + (cat === activeCat ? " active" : "");
        const n = document.createElement("span"); n.textContent = cat || "All";
        const c = document.createElement("span"); c.className = "cnt"; c.textContent = cnt;
        b.append(n, c);
        b.onclick = () => { activeCat = cat; activeSub = ""; renderCats(); populateSubs(); apply(); };
        el.appendChild(b);
      });
    }

    function populateRetailers() {
      const counts = new Map();
      allItems.forEach(x => counts.set(x.r, (counts.get(x.r)||0)+1));
      const sel = document.getElementById("retailerSelect"); sel.replaceChildren();
      const o0 = document.createElement("option"); o0.value = ""; o0.textContent = "All retailers"; sel.appendChild(o0);
      [...counts.entries()].sort((a,b) => b[1]-a[1]).forEach(([r, cnt]) => {
        const o = document.createElement("option"); o.value = r; o.textContent = `${r} (${cnt})`; sel.appendChild(o);
      });
      sel.value = counts.has(activeRetailer) ? activeRetailer : "";
    }

    function populateSubs() {
      const wrap = document.getElementById("subWrap"), sel = document.getElementById("subSelect");
      if (!activeCat) { wrap.hidden = true; activeSub = ""; return; }
      const subs = [...new Set(allItems.filter(x => x.c === activeCat && x.s).map(x => x.s))].sort();
      if (subs.length <= 1) { wrap.hidden = true; activeSub = ""; return; }
      sel.replaceChildren();
      const o0 = document.createElement("option"); o0.value = ""; o0.textContent = `All (${subs.length})`; sel.appendChild(o0);
      subs.forEach(s => { const o = document.createElement("option"); o.value = s; o.textContent = s; sel.appendChild(o); });
      if (!subs.includes(activeSub)) activeSub = "";
      sel.value = activeSub; wrap.hidden = false;
    }

    function renderCollections() {
      const el = document.getElementById("colGrid"); el.replaceChildren();
      COLLECTIONS.forEach(col => {
        const b = document.createElement("button"); b.type = "button"; b.className = "col-card";
        const c = document.createElement("span"); c.className = "col-count"; c.textContent = "CURATED SHELF";
        const h = document.createElement("h3"); h.textContent = col.title;
        const p = document.createElement("p"); p.textContent = col.desc;
        b.append(c, h, p);
        b.onclick = () => {
          activeCat = ""; activeKind = ""; activeRetailer = ""; activeSub = "";
          document.getElementById("kindSelect").value = ""; document.getElementById("retailerSelect").value = "";
          col.apply();
          setTab("catalog"); renderCats(); populateSubs(); apply();
        };
        el.appendChild(b);
      });
    }

    function apply() {
      const terms = activeQ.toLowerCase().trim().split(/\s+/).filter(Boolean);
      const base = activeSort === "diverse" ? diverseItems : allItems;
      filtered = base.filter(x => {
        if (viewTab === "saved" && !savedSet.has(x.u)) return false;
        if (activeCat && x.c !== activeCat) return false;
        if (activeKind && x.k !== activeKind) return false;
        if (activeRetailer && x.r !== activeRetailer) return false;
        if (activeSub && x.s !== activeSub) return false;
        if (!terms.length) return true;
        const h = `${x.t} ${x.d} ${x.c} ${x.k} ${x.s} ${x.o} ${x.r} ${x.h}`.toLowerCase();
        return terms.every(t => h.includes(t));
      });
      if (activeSort === "az") filtered.sort((a, b) => a.t.localeCompare(b.t));
      else if (activeSort === "za") filtered.sort((a, b) => b.t.localeCompare(a.t));
      else if (activeSort === "cat") filtered.sort((a, b) => a.c.localeCompare(b.c) || a.t.localeCompare(b.t));
      document.getElementById("clearQ").hidden = !activeQ;
      syncURL(); render(true);
    }

    function render(reset = false) {
      if (reset) shown = PAGE_SIZE;
      const slice = filtered.slice(0, shown);
      const grid = document.getElementById("grid"); grid.replaceChildren();
      if (!slice.length) {
        const div = document.createElement("div"); div.className = "empty";
        div.textContent = viewTab === "saved" && !savedSet.size
          ? "No saved items yet. Hover any card and click ☆ to build your wishlist."
          : "No matching items. Try a broader query or reset filters.";
        grid.appendChild(div);
      } else {
        const frag = document.createDocumentFragment();
        slice.forEach((it, idx) => {
          const card = document.createElement("article");
          const isS = savedSet.has(it.u);
          card.className = "card" + (isS ? " is-saved" : "");
          card.tabIndex = 0;
          card.setAttribute("role", "button");
          card.setAttribute("aria-label", `${it.t} — ${it.c}`);
          const glow = document.createElement("div"); glow.className = "card-glow";
          glow.style.background = `radial-gradient(circle at 88% 12%, ${colorOf(it.c)}, transparent 62%)`;
          const head = document.createElement("div"); head.className = "card-head";
          head.appendChild(makeFav(it));
          const acts = document.createElement("div"); acts.className = "card-actions";
          const sb = document.createElement("button"); sb.type = "button";
          sb.className = "fab" + (isS ? " saved" : ""); sb.title = isS ? "Remove" : "Save"; sb.textContent = isS ? "★" : "☆";
          sb.onclick = e => {
            e.stopPropagation();
            if (savedSet.has(it.u)) { savedSet.delete(it.u); toast("Removed"); } else { savedSet.add(it.u); toast("Saved"); }
            savePersist();
            if (viewTab === "saved") apply();
            else {
              const n = savedSet.has(it.u);
              card.classList.toggle("is-saved", n);
              sb.className = "fab" + (n ? " saved" : "");
              sb.textContent = n ? "★" : "☆";
            }
          };
          const cb = document.createElement("button"); cb.type = "button"; cb.className = "fab"; cb.title = "Copy URL"; cb.textContent = "⧉";
          cb.onclick = async e => { e.stopPropagation(); try { await navigator.clipboard.writeText(it.u); toast("Copied link"); } catch (_) { toast(it.h); } };
          const vb = document.createElement("a"); vb.className = "fab"; vb.href = it.u; vb.target = "_blank"; vb.rel = "noopener noreferrer"; vb.title = "View item"; vb.textContent = "↗";
          vb.onclick = e => e.stopPropagation();
          acts.append(sb, cb, vb); head.appendChild(acts);

          const body = document.createElement("div"); body.className = "card-body";
          const h3 = document.createElement("h3"); h3.className = "card-title"; h3.textContent = it.t;
          const p = document.createElement("p"); p.className = "card-desc"; p.textContent = it.d;
          body.append(h3, p);

          const meta = document.createElement("div"); meta.className = "card-meta";
          const cTag = document.createElement("span"); cTag.className = "pill-tag pill-accent"; cTag.textContent = it.s || it.c;
          meta.appendChild(cTag);
          if (it.k === "Brands") {
            const bt = document.createElement("span"); bt.className = "pill-tag pill-brass"; bt.textContent = "Brand"; meta.appendChild(bt);
          } else {
            const rt = document.createElement("span"); rt.className = "pill-tag"; rt.textContent = it.r; meta.appendChild(rt);
          }
          if (it.o) {
            const ot = document.createElement("span"); ot.className = "pill-tag"; ot.textContent = it.o; meta.appendChild(ot);
          }
          const dom = document.createElement("span"); dom.className = "domain"; dom.textContent = it.h;
          meta.appendChild(dom);

          card.append(glow, head, body, meta);
          card.onclick = () => openDetail(idx);
          card.onkeydown = e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openDetail(idx); } };
          frag.appendChild(card);
        });
        grid.appendChild(frag);
      }
      document.getElementById("countTxt").textContent = `${filtered.length.toLocaleString()} ${filtered.length === 1 ? "item" : "items"}`;
      document.getElementById("moreBtn").hidden = shown >= filtered.length;
      const hasF = Boolean(activeQ || activeCat || activeKind || activeRetailer || activeSub || activeSort !== "diverse");
      document.getElementById("resetBtn").hidden = !hasF;
      document.getElementById("exportSavedBtn").hidden = !(viewTab === "saved" && savedSet.size > 0);
    }

    function openDetail(idx) {
      if (!filtered.length) return;
      curIdx = (idx + filtered.length) % filtered.length;
      const it = filtered[curIdx];
      document.getElementById("dVisit").href = it.u;
      const ds = document.getElementById("dSave");
      ds.textContent = savedSet.has(it.u) ? "Saved ★" : "Save ☆";
      ds.onclick = () => {
        if (savedSet.has(it.u)) savedSet.delete(it.u); else savedSet.add(it.u);
        savePersist(); openDetail(curIdx); render(false);
      };
      renderTab(it);
      const dm = document.getElementById("detailModal");
      if (!dm.open) dm.showModal();
    }

    function renderTab(it) {
      const el = document.getElementById("tabContent"); el.replaceChildren();
      if (curTab === "overview") {
        const top = document.createElement("div"); top.style.cssText = "display:flex;align-items:center;gap:14px;margin-bottom:14px";
        top.appendChild(makeFav(it, 48));
        const tx = document.createElement("div");
        const h = document.createElement("h2"); h.id = "dTitle"; h.style.cssText = "margin:0;font-size:22px;letter-spacing:-.02em"; h.textContent = it.t;
        const dm = document.createElement("div"); dm.className = "domain"; dm.textContent = it.h;
        tx.append(h, dm); top.appendChild(tx);
        const p = document.createElement("p"); p.style.cssText = "color:var(--muted);font-size:15px;margin:0"; p.textContent = it.d;
        const kv = document.createElement("div"); kv.className = "kv";
        [["CATEGORY", it.c], ["SECTION", it.s || "—"], ["TYPE", it.k], ["RETAILER", it.r], ["ORIGIN", it.o || "—"], ["DOMAIN", it.h]].forEach(([k, v]) => {
          const c = document.createElement("div"); c.className = "kv-cell";
          const s = document.createElement("span"); s.textContent = k;
          const st = document.createElement("strong"); st.textContent = v;
          c.append(s, st); kv.appendChild(c);
        });
        el.append(top, p, kv);
      } else {
        const raw = curTab === "md" ? `- [${it.t}](${it.u}) — ${it.d}` : JSON.stringify(it, null, 2);
        const pre = document.createElement("pre"); pre.className = "m-pre"; pre.textContent = raw;
        const cb = document.createElement("button"); cb.type = "button"; cb.className = "cta"; cb.textContent = `Copy ${curTab.toUpperCase()}`;
        cb.onclick = async () => { try { await navigator.clipboard.writeText(raw); toast(`Copied ${curTab.toUpperCase()}`); } catch (_) {} };
        el.append(pre, cb);
      }
    }

    function setTab(t) {
      viewTab = t;
      document.querySelectorAll("[data-view-tab]").forEach(b => b.classList.toggle("active", b.dataset.viewTab === t));
      document.getElementById("collectionsSec").hidden = t !== "collections";
      document.getElementById("dirWrap").hidden = t === "collections";
      document.getElementById("heroSec").hidden = t === "collections";
      if (t !== "collections") apply(); else syncURL();
    }

    function openCmd() { const m = document.getElementById("cmdModal"); document.getElementById("cmdInput").value = ""; renderCmd(""); m.showModal(); document.getElementById("cmdInput").focus(); }
    function renderCmd(val) {
      const t = val.toLowerCase().trim();
      cmdResults = allItems.filter(x => !t || `${x.t} ${x.c} ${x.o} ${x.h} ${x.d}`.toLowerCase().includes(t)).slice(0, 24);
      cmdSel = 0; drawCmd();
    }
    function drawCmd() {
      const list = document.getElementById("cmdList"); list.replaceChildren();
      cmdResults.forEach((it, i) => {
        const b = document.createElement("button"); b.type = "button"; b.className = "cmd-item" + (i === cmdSel ? " sel" : "");
        b.appendChild(makeFav(it, 30));
        const tx = document.createElement("div"); tx.style.minWidth = "0";
        const nm = document.createElement("div"); nm.style.cssText = "font-weight:600;font-size:13.5px"; nm.textContent = it.t;
        const sb = document.createElement("div"); sb.style.cssText = "font-size:12px;color:var(--muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis"; sb.textContent = `${it.c} · ${it.r}${it.o ? " · "+it.o : ""}`;
        tx.append(nm, sb); b.appendChild(tx);
        b.onclick = () => { document.getElementById("cmdModal").close(); window.open(it.u, "_blank", "noopener,noreferrer"); };
        list.appendChild(b);
      });
    }

    document.querySelectorAll("[data-view-tab]").forEach(b => b.onclick = () => setTab(b.dataset.viewTab));
    document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
      curTab = b.dataset.tab; document.querySelectorAll("[data-tab]").forEach(x => x.classList.toggle("active", x === b)); renderTab(filtered[curIdx]);
    });
    document.querySelectorAll(".sug").forEach(b => b.onclick = () => { activeQ = b.dataset.q; document.getElementById("heroQ").value = activeQ; apply(); });
    document.getElementById("heroForm").onsubmit = e => { e.preventDefault(); activeQ = document.getElementById("heroQ").value; apply(); };
    document.getElementById("heroQ").oninput = e => { activeQ = e.target.value; apply(); };
    document.getElementById("clearQ").onclick = () => { activeQ = ""; document.getElementById("heroQ").value = ""; apply(); };
    document.getElementById("kindSelect").onchange = e => { activeKind = e.target.value; apply(); };
    document.getElementById("retailerSelect").onchange = e => { activeRetailer = e.target.value; apply(); };
    document.getElementById("subSelect").onchange = e => { activeSub = e.target.value; apply(); };
    document.getElementById("sortSelect").onchange = e => { activeSort = e.target.value; apply(); };
    document.getElementById("refineBtn").onclick = () => { const p = document.getElementById("refinePanel"); p.hidden = !p.hidden; };
    document.getElementById("moreBtn").onclick = () => { shown += PAGE_SIZE; render(false); };
    document.getElementById("resetBtn").onclick = () => {
      activeQ = ""; activeCat = ""; activeKind = ""; activeRetailer = ""; activeSub = ""; activeSort = "diverse";
      document.getElementById("heroQ").value = ""; document.getElementById("kindSelect").value = "";
      document.getElementById("retailerSelect").value = ""; document.getElementById("sortSelect").value = "diverse";
      renderCats(); populateSubs(); apply();
      document.getElementById("catPills").scrollLeft = 0;
    };
    document.getElementById("exportSavedBtn").onclick = async () => {
      const md = allItems.filter(x => savedSet.has(x.u)).map(x => `- [${x.t}](${x.u}) — ${x.d}`).join("\n");
      try { await navigator.clipboard.writeText(md); toast(`Copied ${savedSet.size} items as Markdown`); } catch (_) {}
    };
    const setDens = (mode) => {
      const g = document.getElementById("grid");
      g.classList.toggle("cols2", mode === "2"); g.classList.toggle("list-view", mode === "list");
      ["col2","col3","colList"].forEach(id => document.getElementById(id).classList.remove("active"));
      document.getElementById(mode === "2" ? "col2" : mode === "list" ? "colList" : "col3").classList.add("active");
    };
    document.getElementById("col2").onclick = () => setDens("2");
    document.getElementById("col3").onclick = () => setDens("3");
    document.getElementById("colList").onclick = () => setDens("list");
    document.getElementById("prevBtn").onclick = () => openDetail(curIdx - 1);
    document.getElementById("nextBtn").onclick = () => openDetail(curIdx + 1);
    document.getElementById("dClose").onclick = () => document.getElementById("detailModal").close();
    document.getElementById("detailModal").onclick = e => { if (e.target.id === "detailModal") e.target.close(); };
    document.getElementById("surpriseBtn").onclick = () => openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
    document.getElementById("cmdBtn").onclick = openCmd;
    document.getElementById("mobileCmd").onclick = openCmd;
    document.getElementById("cmdModal").onclick = e => { if (e.target.id === "cmdModal") e.target.close(); };
    document.getElementById("cmdInput").oninput = e => renderCmd(e.target.value);
    document.getElementById("cmdInput").onkeydown = e => {
      if (e.key === "ArrowDown") { e.preventDefault(); cmdSel = Math.min(cmdSel + 1, cmdResults.length - 1); drawCmd(); }
      else if (e.key === "ArrowUp") { e.preventDefault(); cmdSel = Math.max(cmdSel - 1, 0); drawCmd(); }
      else if (e.key === "Enter" && cmdResults[cmdSel]) { e.preventDefault(); document.getElementById("cmdModal").close(); window.open(cmdResults[cmdSel].u, "_blank", "noopener,noreferrer"); }
    };

    const subM = document.getElementById("submitModal"), subErr = document.getElementById("subErr");
    document.getElementById("submitNavBtn").onclick = () => { subErr.hidden = true; subM.showModal(); };
    document.getElementById("subClose").onclick = () => subM.close();
    subM.onclick = e => { if (e.target === subM) subM.close(); };
    function validateSub(fd) {
      const url = (fd.get("url") || "").trim();
      if (!url.startsWith("https://")) return "URL must start with https://";
      const norm = url.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase();
      const dup = allItems.find(x => x.u.replace(/\/+$/, "").replace(/^https:\/\/www\./, "https://").toLowerCase() === norm);
      if (dup) return `Already listed in ${dup.c}: ${dup.t}`;
      return "";
    }
    document.getElementById("subCopyMd").onclick = async () => {
      const fd = new FormData(document.getElementById("subForm"));
      const err = validateSub(fd);
      if (err) { subErr.textContent = err; subErr.hidden = false; return; }
      subErr.hidden = true;
      const md = `- [${fd.get("title")}](${fd.get("url")}) — ${fd.get("desc")}`;
      try { await navigator.clipboard.writeText(md); toast("Copied Markdown entry"); } catch (_) {}
    };
    document.getElementById("subForm").onsubmit = e => {
      e.preventDefault();
      const fd = new FormData(e.target);
      const err = validateSub(fd);
      if (err) { subErr.textContent = err; subErr.hidden = false; return; }
      const title = encodeURIComponent(`Add ${fd.get("title")} to ${fd.get("cat")}`);
      const body = encodeURIComponent(`- [${fd.get("title")}](${fd.get("url")}) — ${fd.get("desc")}\n\nCategory: ${fd.get("cat")}`);
      window.open(`https://github.com/aamirmanisa/Products/issues/new?title=${title}&body=${body}`, "_blank", "noopener,noreferrer");
      subM.close();
    };

    document.addEventListener("keydown", e => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openCmd(); }
      else if (e.key === "/" && !["INPUT","TEXTAREA"].includes(document.activeElement.tagName) && !document.querySelector("dialog[open]")) {
        e.preventDefault(); document.getElementById("heroQ").focus();
      }
    });

    fetch("data.json").then(r => r.json()).then(data => {
      categories = data.categories; allItems = data.items; diverseItems = roundRobin(allItems);
      const brands = allItems.filter(x => x.k === "Brands").length;
      document.getElementById("heroSub").textContent = `${allItems.length.toLocaleString()} durable picks & ${brands} heritage brands across ${categories.length} categories.`;
      savePersist(); readURL(); renderCats(); populateRetailers(); populateSubs(); renderCollections();
      setTab(viewTab);
    }).catch(() => { document.getElementById("heroSub").textContent = "Failed to load catalog data."; });
  </script>
</body>
</html>
"""


def main():
    categories, items = parse_readme()
    assert len(items) > 700, f"Unexpectedly few items: {len(items)}"
    assert all(x["u"].startswith("https://") for x in items), "Found non-HTTPS URL"
    with open(os.path.join(OUT_DIR, "data.json"), "w", encoding="utf-8") as f:
        json.dump({"categories": categories, "items": items}, f, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(OUT_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(HTML)
    with open(os.path.join(OUT_DIR, "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON_SVG)
    print(f"Built Products Swiss Curated v2: {len(items)} items across {len(categories)} categories")


if __name__ == "__main__":
    main()
