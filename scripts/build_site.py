#!/usr/bin/env python3
"""Build Directory static BIFL catalog site for Products from README.md."""
import datetime
import hashlib
import html as html_lib
import json
import os
from pathlib import Path
import re
import shutil
import struct
from urllib.parse import quote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site")
SITE_URL = "https://aamirmanisa.github.io/Products/"
REPO_URL = "https://github.com/aamirmanisa/Products"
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

    skip_h2 = {"resources", "contents", "featured categories", "contribute in 60 seconds"}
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
</svg>
"""


def build_favicon_ico() -> bytes:
    """Generate a valid 16x16 32-bit BGRA ICO matching favicon.svg."""
    w, h = 16, 16
    pixels = bytearray()
    # BMP rows are stored bottom-up
    for y in range(h - 1, -1, -1):
        for x in range(w):
            dx = x - 7.5
            dy = y - 7.5
            dist2 = dx * dx + dy * dy
            if dist2 > 8.0 * 8.0:
                pixels.extend((0, 0, 0, 0))
            elif 4.5 <= x <= 10.5 and 6.8 <= y <= 8.2:
                # Amber horizontal bar (#F59E0B -> BGR: 0x0B, 0x9E, 0xF5)
                pixels.extend((0x0B, 0x9E, 0xF5, 0xFF))
            elif 6.8 <= x <= 8.2 and 4.5 <= y <= 10.5:
                # Emerald vertical bar (#6EE7B7 -> BGR: 0xB7, 0xE7, 0x6E)
                pixels.extend((0xB7, 0xE7, 0x6E, 0xFF))
            else:
                # Dark circle (#1C1917 -> BGR: 0x17, 0x19, 0x1C)
                pixels.extend((0x17, 0x19, 0x1C, 0xFF))
    # AND mask: 16 bits padded to 4-byte row boundary = 4 bytes per row
    and_mask = b"\x00" * (h * 4)
    dib = struct.pack(
        "<IIIHHIIIIII",
        40,        # biSize
        w,         # biWidth
        h * 2,     # biHeight (XOR + AND)
        1,         # biPlanes
        32,        # biBitCount
        0,         # biCompression (BI_RGB)
        len(pixels) + len(and_mask),
        0, 0, 0, 0,
    )
    image_data = dib + bytes(pixels) + and_mask
    icon_dir = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack(
        "<BBBBHHII",
        w, h, 0, 0, 1, 32,
        len(image_data),
        6 + 16,
    )
    return icon_dir + entry + image_data


def build_og_image_svg(item_count: int, brand_count: int, cat_count: int) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 630" width="1200" height="630">
  <rect width="1200" height="630" fill="#FAF8F4"/>
  <rect x="48" y="48" width="1104" height="534" rx="28" fill="#F2EFE8" stroke="#E3DFD6" stroke-width="2"/>
  <g transform="translate(108 108)">
    <rect width="72" height="72" rx="36" fill="#1C1917"/>
    <line x1="22" y1="36" x2="50" y2="36" stroke="#F59E0B" stroke-width="6" stroke-linecap="round"/>
    <line x1="36" y1="22" x2="36" y2="50" stroke="#6EE7B7" stroke-width="6" stroke-linecap="round"/>
  </g>
  <text x="108" y="295" font-family="DM Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="108" font-weight="700" letter-spacing="-4" fill="#1C1917">Products</text>
  <text x="108" y="362" font-family="DM Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif" font-size="34" font-weight="400" fill="#5E5952">Buy-It-For-Life catalog built directly from README.md.</text>
  <line x1="108" y1="426" x2="1092" y2="426" stroke="#E3DFD6" stroke-width="2"/>
  <g font-family="JetBrains Mono, ui-monospace, SFMono-Regular, Menlo, monospace">
    <text x="108" y="492" font-size="40" font-weight="600" fill="#2F5D46">{item_count:,}</text>
    <text x="108" y="524" font-size="18" fill="#5E5952">CURATED ITEMS</text>
    <text x="410" y="492" font-size="40" font-weight="600" fill="#B45309">{brand_count:,}</text>
    <text x="410" y="524" font-size="18" fill="#5E5952">HERITAGE BRANDS</text>
    <text x="730" y="492" font-size="40" font-weight="600" fill="#1C1917">{cat_count}</text>
    <text x="730" y="524" font-size="18" fill="#5E5952">CATEGORIES</text>
  </g>
</svg>
"""


def build_json_ld(categories, items) -> str:
    counts = {}
    for x in items:
        counts[x["c"]] = counts.get(x["c"], 0) + 1
    top_cats = sorted(categories, key=lambda c: -counts.get(c, 0))[:12]
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "name": "Products — Buy It For Life Catalog",
                "url": SITE_URL,
                "description": f"Curated buy-it-for-life catalog of {len(items)} durable products and heritage brands across {len(categories)} categories.",
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": {
                        "@type": "EntryPoint",
                        "urlTemplate": f"{SITE_URL}?q={{search_term_string}}",
                    },
                    "query-input": "required name=search_term_string",
                },
            },
            {
                "@type": "ItemList",
                "name": "Top Categories",
                "numberOfItems": len(top_cats),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": i + 1,
                        "name": c,
                        "url": f"{SITE_URL}?cat={quote(c)}",
                    }
                    for i, c in enumerate(top_cats)
                ],
            },
        ],
    }
    return json.dumps(data, ensure_ascii=False, indent=2)


def build_manifest(item_count: int, cat_count: int) -> str:
    manifest = {
        "name": "Products — Buy It For Life Catalog",
        "short_name": "Products",
        "description": f"{item_count:,} curated buy-it-for-life products and heritage brands across {cat_count} categories.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "theme_color": "#FAFAFA",
        "background_color": "#FAF8F4",
        "icons": [
            {
                "src": "favicon.svg",
                "sizes": "any",
                "type": "image/svg+xml",
                "purpose": "any",
            },
            {
                "src": "favicon.ico",
                "sizes": "16x16",
                "type": "image/x-icon",
            },
        ],
        "shortcuts": [
            {
                "name": "Collections",
                "url": "./?view=collections",
                "description": "Browse curated BIFL shelves",
            },
            {
                "name": "Saved Items",
                "url": "./?view=saved",
                "description": "View your bookmarked picks",
            },
        ],
    }
    return json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"


def build_sw(cache_version: str) -> str:
    return f"""/* Products Service Worker — Directory */
const CACHE_NAME = "products-{cache_version}";
const SHELL_ASSETS = [
  "./",
  "./index.html",
  "./favicon.svg",
  "./favicon.ico",
  "./manifest.webmanifest",
  "./og-image.svg",
];

self.addEventListener("install", (event) => {{
  event.waitUntil(
    caches.open(CACHE_NAME).then((cache) => cache.addAll(SHELL_ASSETS))
  );
}});

self.addEventListener("activate", (event) => {{
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(
        keys
          .filter((key) => key.startsWith("products-") && key !== CACHE_NAME)
          .map((key) => caches.delete(key))
      )
    ).then(() => self.clients.claim())
  );
}});

self.addEventListener("message", (event) => {{
  if (event.data && event.data.type === "SKIP_WAITING") {{
    self.skipWaiting();
  }}
}});

self.addEventListener("fetch", (event) => {{
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  // Stale-while-revalidate for catalog data.json
  if (url.pathname.endsWith("/data.json") || url.pathname === "/data.json") {{
    event.respondWith(
      caches.open(CACHE_NAME).then(async (cache) => {{
        const cached = await cache.match(req);
        const network = fetch(req)
          .then((res) => {{
            if (res && res.ok) cache.put(req, res.clone());
            return res;
          }})
          .catch(() => cached);
        return cached || network;
      }})
    );
    return;
  }}

  // Cache-first for shell and static assets
  event.respondWith(
    caches.match(req).then((cached) => {{
      if (cached) return cached;
      return fetch(req).then((res) => {{
        if (res && res.ok && (req.mode === "navigate" || SHELL_ASSETS.some((a) => url.pathname.endsWith(a.replace("./", "/"))))) {{
          const copy = res.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(req, copy));
        }}
        return res;
      }});
    }})
  );
}});
"""


def build_llms_txt(categories, items) -> str:
    brands = sum(1 for x in items if x["k"] == "Brands")
    counts = {}
    for x in items:
        counts[x["c"]] = counts.get(x["c"], 0) + 1
    lines = [
        "# Products — Buy It For Life Catalog",
        "",
        f"> A Swiss-minimalist, zero-ad catalog of {len(items)} durable buy-it-for-life products, {brands} heritage brands, and workshop tools across {len(categories)} categories, built directly from README.md.",
        "",
        "## Categories",
        "",
    ]
    for c in categories:
        cnt = counts.get(c, 0)
        anchor = re.sub(r"[^a-z0-9\s-]", "", c.lower()).strip().replace(" ", "-")
        lines.append(f"- [{c}]({REPO_URL}#{anchor}) ({cnt} items) — [Browse web view]({SITE_URL}?cat={quote(c)})")
    lines.extend([
        "",
        "## Resources",
        "",
        f"- [Full Catalog Markdown]({SITE_URL}llms-full.txt)",
        f"- [Structured JSON Data]({SITE_URL}data.json)",
        f"- [RSS Feed]({SITE_URL}feed.xml)",
        f"- [GitHub Repository]({REPO_URL})",
        "",
    ])
    return "\n".join(lines)


def build_llms_full_txt(categories, items) -> str:
    lines = [
        "# Products — Complete Buy It For Life Catalog",
        "",
        f"> {len(items)} curated entries across {len(categories)} categories. Source: {REPO_URL}",
        "",
    ]
    for c in categories:
        cat_items = [x for x in items if x["c"] == c]
        if not cat_items:
            continue
        lines.append(f"## {c}")
        lines.append("")
        kinds = []
        for x in cat_items:
            if x["k"] not in kinds:
                kinds.append(x["k"])
        for k in kinds:
            k_items = [x for x in cat_items if x["k"] == k]
            lines.append(f"### {k}")
            lines.append("")
            for x in k_items:
                meta = []
                if x["o"]:
                    meta.append(x["o"])
                if x["s"]:
                    meta.append(x["s"])
                meta_str = f" ({', '.join(meta)})" if meta else ""
                lines.append(f"- [{x['t']}]({x['u']}){meta_str} — {x['d']}")
            lines.append("")
    return "\n".join(lines)


def build_sitemap(categories) -> str:
    today = datetime.date.today().isoformat()
    urls = [
        (SITE_URL, "weekly", "1.0"),
        (f"{SITE_URL}?view=collections", "weekly", "0.8"),
        (f"{SITE_URL}?view=saved", "monthly", "0.4"),
    ]
    for c in categories:
        urls.append((f"{SITE_URL}?cat={quote(c)}", "weekly", "0.7"))
    body = []
    for loc, freq, prio in urls:
        body.append(
            f"  <url>\n"
            f"    <loc>{html_lib.escape(loc, quote=True)}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n"
            f"    <changefreq>{freq}</changefreq>\n"
            f"    <priority>{prio}</priority>\n"
            f"  </url>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(body)
        + "\n</urlset>\n"
    )


def build_feed(categories, items) -> str:
    now_rfc = datetime.datetime.now(datetime.timezone.utc).strftime("%a, %d %b %Y %H:%M:%S +0000")
    counts = {}
    for x in items:
        counts[x["c"]] = counts.get(x["c"], 0) + 1
    entries = []
    for c in categories:
        cnt = counts.get(c, 0)
        sample = [x["t"] for x in items if x["c"] == c][:5]
        link = f"{SITE_URL}?cat={quote(c)}"
        desc = f"{cnt} curated BIFL picks including: {', '.join(sample)}."
        entries.append(
            f"    <item>\n"
            f"      <title>{html_lib.escape(c)} ({cnt} picks)</title>\n"
            f"      <link>{html_lib.escape(link, quote=True)}</link>\n"
            f"      <guid isPermaLink=\"true\">{html_lib.escape(link, quote=True)}</guid>\n"
            f"      <pubDate>{now_rfc}</pubDate>\n"
            f"      <description>{html_lib.escape(desc)}</description>\n"
            f"    </item>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0">\n'
        "  <channel>\n"
        "    <title>Products — Buy It For Life Catalog</title>\n"
        f"    <link>{SITE_URL}</link>\n"
        f"    <description>{len(items)} durable buy-it-for-life products and heritage brands across {len(categories)} categories.</description>\n"
        f"    <lastBuildDate>{now_rfc}</lastBuildDate>\n"
        + "\n".join(entries)
        + "\n  </channel>\n"
        "</rss>\n"
    )


HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" content="#FAFAFA" media="(prefers-color-scheme: light)">
  <meta name="theme-color" content="#0A0A0A" media="(prefers-color-scheme: dark)">
  <meta http-equiv="Content-Security-Policy" content="default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com 'self'; img-src 'self' data:; connect-src 'self'; base-uri 'self'; form-action 'self' https://github.com;">
  <script>
    try {
      const s = localStorage.getItem("color-scheme");
      if (s === "light" || s === "dark") document.querySelector('meta[name="color-scheme"]').content = s;
    } catch (_) {}
  </script>
  <title>Products — Buy It For Life Catalog</title>
  <meta name="description" content="A Swiss-minimalist buy-it-for-life catalog of __ITEM_COUNT__ durable products, heritage brands, and workshop tools across __CAT_COUNT__ categories.">
  <link rel="canonical" href="https://aamirmanisa.github.io/Products/">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="Products Feed" href="feed.xml">
  <meta property="og:title" content="Products — Buy It For Life Catalog">
  <meta property="og:description" content="Discover __ITEM_COUNT__ heirloom tools, durable gear, and everyday essentials.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://aamirmanisa.github.io/Products/">
  <meta property="og:image" content="https://aamirmanisa.github.io/Products/og-image.png">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="Products — Buy It For Life Catalog">
  <meta name="twitter:description" content="Discover __ITEM_COUNT__ heirloom tools, durable gear, and everyday essentials.">
  <meta name="twitter:image" content="https://aamirmanisa.github.io/Products/og-image.png">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <link rel="icon" href="favicon.ico" sizes="any">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap" rel="stylesheet">
  <script type="application/ld+json">
__JSONLD__
  </script>
  <script type="speculationrules">
    {
      "prefetch": [
        {
          "where": {
            "and": [
              { "href_matches": "/*" },
              { "not": { "href_matches": "/*/sw.js" } }
            ]
          },
          "eagerness": "moderate"
        }
      ]
    }
  </script>
  <style>
    @view-transition { navigation: auto; }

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
    @supports (color: contrast-color(red)) {
      :root {
        --inv-ink: contrast-color(var(--inv-bg));
      }
    }
    :root:has(> head > meta[name="color-scheme"][content="dark"]) { color-scheme: dark; }
    :root:has(> head > meta[name="color-scheme"][content="light"]) { color-scheme: light; }

    [hidden] { display: none !important; }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body { margin: 0; background: var(--bg); color: var(--ink); font-family: var(--font); line-height: 1.45; -webkit-font-smoothing: antialiased; }

    .skip-link {
      position: fixed; top: 8px; left: 8px; z-index: 100;
      padding: 8px 14px; border-radius: 99px;
      background: var(--inv-bg); color: var(--inv-ink);
      font-size: 13px; font-weight: 600; text-decoration: none;
      transform: translateY(-200%); transition: transform 140ms var(--ease);
    }
    .skip-link:focus, .skip-link:focus-visible { transform: translateY(0); outline: 2px solid var(--accent); outline-offset: 2px; }

    .scroll-progress {
      position: fixed; top: 0; left: 0; right: 0; height: 2px; z-index: 50;
      background: var(--accent); transform-origin: 0 50%; transform: scaleX(0);
      pointer-events: none;
    }
    @supports (animation-timeline: scroll()) {
      @keyframes grow-progress { from { transform: scaleX(0); } to { transform: scaleX(1); } }
      .scroll-progress { animation: grow-progress linear both; animation-timeline: scroll(root block); }
    }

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
    #shortcutsTrig { anchor-name: --shortcuts-btn; font-family: var(--mono); font-weight: 600; }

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

    h1, h2, .col-card h3 { text-wrap: balance; }
    .hero p, .col-card p, .card-desc, #detailModal p { text-wrap: pretty; }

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
    .bar-right { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; font-size: 13px; color: var(--muted); font-variant-numeric: tabular-nums; }
    .saved-actions { display: inline-flex; align-items: center; gap: 4px; flex-wrap: wrap; }
    .seg { display: inline-flex; background: var(--surface); padding: 3px; border-radius: 99px; border: 1px solid var(--line); }
    .seg button { border: 0; background: transparent; color: var(--muted); font: inherit; font-size: 12px; font-weight: 600; padding: 5px 10px; border-radius: 99px; cursor: pointer; white-space: nowrap; }
    .seg button.active { background: var(--bg); color: var(--ink); box-shadow: 0 1px 2px rgba(0,0,0,0.08); }
    .seg .mobile-only-seg { display: none; }

    .refine {
      max-width: 1380px; margin: 0 auto 14px; padding: 0 24px;
      opacity: 1; transform: translateY(0);
      transition: opacity 180ms var(--ease), transform 180ms var(--ease), display 180ms allow-discrete;
    }
    @starting-style {
      .refine:not([hidden]) { opacity: 0; transform: translateY(-6px); }
    }
    .refine-inner { padding: 14px 18px; border-radius: 16px; border: 1px solid var(--line); background: var(--surface); display: flex; gap: 14px; flex-wrap: wrap; align-items: center; }
    .refine-inner label { font-size: 12px; font-weight: 600; color: var(--muted); display: inline-flex; align-items: center; gap: 7px; max-width: 100%; }
    .refine-inner select { font: inherit; font-size: 13px; padding: 6px 10px; border-radius: 8px; border: 1px solid var(--line); background: var(--bg); color: var(--ink); max-width: min(210px, 68vw); }

    .grid-wrap { max-width: 1380px; margin: 0 auto; padding: 0 24px 36px; container-type: inline-size; container-name: catalog; }
    .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
    .grid.cols2 { grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 18px; }
    .grid.cols2 article.card { aspect-ratio: auto; min-height: 230px; }
    .grid.list-view { grid-template-columns: 1fr; gap: 0; border: 1px solid var(--line); border-radius: 16px; overflow: hidden; background: var(--surface); }

    article.card {
      position: relative; aspect-ratio: auto; min-height: 236px; border-radius: 16px; overflow: hidden;
      border: 1px solid var(--line); background: var(--surface); padding: 20px;
      display: flex; flex-direction: column; justify-content: space-between; cursor: pointer;
      content-visibility: auto; contain-intrinsic-size: 0 236px;
      view-transition-class: card;
      transition: transform 180ms var(--ease), border-color 180ms var(--ease);
    }
    article.card:hover { transform: translateY(-2px); border-color: var(--line-strong); }
    article.card:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .card-glow { position: absolute; inset: 0; opacity: 0.13; pointer-events: none; }
    .card-head { position: relative; display: flex; align-items: flex-start; justify-content: space-between; gap: 10px; }
    .fav {
      width: 38px; height: 38px; border-radius: 11px;
      background: var(--bg); border: 1px solid var(--line);
      display: grid; place-items: center; font-weight: 700; font-size: 13px; letter-spacing: -0.02em;
      color: var(--accent); flex: none; user-select: none;
    }
    .card-actions { display: flex; gap: 6px; opacity: 0; transform: translateY(-4px); transition: 150ms var(--ease); }
    article.card:hover .card-actions, article.card:focus-within .card-actions, article.card.is-saved .card-actions { opacity: 1; transform: none; }
    .fab { width: 32px; height: 32px; border-radius: 99px; border: 1px solid var(--line); background: var(--bg); color: var(--ink); cursor: pointer; display: grid; place-items: center; font-size: 13px; text-decoration: none; }
    .fab:hover { border-color: var(--line-strong); transform: scale(1.06); }
    .fab.saved { background: var(--save-soft); border-color: var(--save); color: var(--save); }
    .card-body { position: relative; margin-top: auto; padding-top: 12px; min-width: 0; }
    .card-title { margin: 0 0 6px; font-size: 18px; font-weight: 700; letter-spacing: -0.02em; line-height: 1.2; overflow-wrap: anywhere; }
    .card-desc { margin: 0; font-size: 13px; color: var(--muted); display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .card-meta { position: relative; display: flex; align-items: center; gap: 6px; flex-wrap: wrap; margin-top: 14px; min-width: 0; }
    .pill-tag { background: var(--bg); border: 1px solid var(--line); padding: 3px 9px; border-radius: 99px; font-size: 11px; font-weight: 600; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 170px; }
    .pill-brass { background: var(--brass-soft); color: var(--brass); border: 0; }
    .pill-accent { background: var(--accent-soft); color: var(--accent); border: 0; }
    .domain { margin-left: auto; font-family: var(--mono); font-size: 11px; color: var(--muted); min-width: 0; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

    @container catalog (max-width: 640px) {
      article.card { padding: 16px; }
      .card-title { font-size: 16px; }
    }
    @container catalog (min-width: 1180px) {
      .grid:not(.list-view):not(.cols2) article.card { aspect-ratio: 16 / 10; padding: 22px; }
      .grid:not(.list-view):not(.cols2) .card-title { font-size: 18.5px; }
    }

    .grid.list-view article.card {
      aspect-ratio: auto; min-height: 0; border: 0; border-bottom: 1px solid var(--line); border-radius: 0;
      padding: 12px 18px; flex-direction: row; align-items: center; gap: 14px;
      content-visibility: visible; contain-intrinsic-size: auto;
    }
    .grid.list-view article.card:last-child { border-bottom: 0; }
    .grid.list-view article.card:hover { transform: none; background: var(--surface-2); }
    .grid.list-view .card-glow { display: none; }
    .grid.list-view .card-head { display: contents; }
    .grid.list-view .fav { order: 0; }
    .grid.list-view .card-actions { opacity: 1; transform: none; order: 3; margin-left: 8px; flex: none; }
    .grid.list-view .card-body { order: 1; margin-top: 0; padding-top: 0; flex: 1; min-width: 0; display: flex; gap: 14px; align-items: center; }
    .grid.list-view .card-title { margin: 0; font-size: 14.5px; min-width: 180px; max-width: 240px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .grid.list-view .card-desc { -webkit-line-clamp: 1; flex: 1; min-width: 0; }
    .grid.list-view .card-meta { order: 2; margin-top: 0; flex: none; }
    .grid.list-view .domain { display: none; }

    .load-wrap { display: flex; justify-content: center; padding: 16px 0 40px; gap: 10px; }
    .empty { grid-column: 1 / -1; text-align: center; padding: 64px 20px; border: 1px dashed var(--line-strong); border-radius: 16px; color: var(--muted); }

    footer.site-footer { border-top: 1px solid var(--line); padding: 28px 24px 0; max-width: 1380px; margin: 0 auto; overflow: hidden; }
    .foot-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; font-size: 13px; color: var(--muted); }
    .foot-row a { color: var(--ink); text-decoration: none; font-weight: 500; }
    .foot-row a:hover { color: var(--accent); }
    .foot-link-btn { border: 0; background: transparent; color: var(--ink); font: inherit; font-weight: 500; padding: 0; cursor: pointer; }
    .foot-link-btn:hover { color: var(--accent); }
    .ghost-word { font-size: clamp(3.5rem, 15vw, 13rem); font-weight: 700; letter-spacing: -0.055em; line-height: 0.8; text-align: center; color: var(--ink); opacity: 0.045; user-select: none; margin-top: 24px; pointer-events: none; }

    dialog {
      border: 1px solid var(--line-strong); border-radius: 20px; background: var(--bg); color: var(--ink);
      padding: 0; width: min(92vw, 680px); max-height: 90dvh; overflow-y: auto;
      box-shadow: 0 32px 80px rgba(0,0,0,0.32);
      opacity: 0; transform: translateY(10px) scale(0.985);
      transition: opacity 180ms var(--ease), transform 180ms var(--ease), display 180ms allow-discrete, overlay 180ms allow-discrete;
    }
    dialog[open] { opacity: 1; transform: translateY(0) scale(1); }
    @starting-style {
      dialog[open] { opacity: 0; transform: translateY(10px) scale(0.985); }
    }
    dialog::backdrop {
      background: rgba(0,0,0,0); backdrop-filter: blur(0px);
      transition: background 180ms var(--ease), backdrop-filter 180ms var(--ease), display 180ms allow-discrete, overlay 180ms allow-discrete;
    }
    dialog[open]::backdrop { background: rgba(0,0,0,0.5); backdrop-filter: blur(6px); }
    @starting-style {
      dialog[open]::backdrop { background: rgba(0,0,0,0); backdrop-filter: blur(0px); }
    }
    dialog.cmd { width: min(92vw, 600px); overflow: hidden; }
    dialog.cmd[open] { display: flex; flex-direction: column; }
    .cmd-bar { display: flex; align-items: center; border-bottom: 1px solid var(--line); flex: none; }
    .cmd-input { flex: 1; min-width: 0; width: 100%; border: 0; background: transparent; color: var(--ink); font: inherit; font-size: 16px; padding: 14px 18px; outline: none; }
    .cmd-ai-btn { margin-right: 12px; flex: none; }
    .cmd-ai-out { margin: 8px 12px 0; padding: 10px 12px; border-radius: 11px; border: 1px solid var(--line); background: var(--surface); font-size: 13px; color: var(--ink); white-space: pre-wrap; flex: none; }
    .cmd-list { flex: 1 1 auto; min-height: 0; max-height: min(390px, calc(90dvh - 110px)); overflow-y: auto; padding: 8px; }
    .cmd-item { display: flex; align-items: center; gap: 12px; padding: 10px 12px; border-radius: 11px; cursor: pointer; color: inherit; border: 0; background: transparent; width: 100%; text-align: left; font: inherit; }
    .cmd-item:hover, .cmd-item.sel { background: var(--surface); }
    .cmd-foot { padding: 10px 16px; border-top: 1px solid var(--line); font-family: var(--mono); font-size: 11px; color: var(--muted); display: flex; gap: 14px; flex-wrap: wrap; flex: none; }
    .m-head { display: flex; align-items: center; justify-content: space-between; padding: 14px 18px; border-bottom: 1px solid var(--line); gap: 8px; flex-wrap: wrap; }
    .m-body { padding: 22px; }
    .m-tabs { display: flex; gap: 6px; margin-bottom: 16px; flex-wrap: wrap; }
    .m-pre { background: var(--surface); border: 1px solid var(--line); border-radius: 12px; padding: 14px; font-family: var(--mono); font-size: 12px; overflow: auto; white-space: pre-wrap; word-break: break-word; margin: 0 0 12px; }
    .kv { display: grid; grid-template-columns: repeat(auto-fit, minmax(130px, 1fr)); gap: 10px; margin-top: 18px; }
    .kv-cell { padding: 10px 12px; border-radius: 11px; border: 1px solid var(--line); background: var(--surface); min-width: 0; }
    .kv-cell span { display: block; font-family: var(--mono); font-size: 10px; color: var(--muted); margin-bottom: 3px; }
    .kv-cell strong { display: block; font-size: 13px; overflow-wrap: anywhere; word-break: break-word; }
    .field { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; font-size: 13px; font-weight: 600; }
    .field input, .field textarea { font: inherit; padding: 10px 12px; border-radius: 10px; border: 1px solid var(--line); background: var(--surface); color: var(--ink); width: 100%; }
    .field-err { font-size: 12px; color: var(--save); margin-top: -6px; margin-bottom: 10px; }

    .shortcuts-pop {
      position: fixed; inset: auto 16px calc(24px + env(safe-area-inset-bottom)) auto; margin: 0; padding: 16px 18px;
      width: min(calc(100vw - 24px), 290px); max-height: 85dvh; overflow-y: auto; border-radius: 16px;
      border: 1px solid var(--line-strong); background: var(--bg); color: var(--ink);
      box-shadow: 0 20px 50px rgba(0,0,0,0.22);
      opacity: 0; transform: translateY(6px);
      transition: opacity 160ms var(--ease), transform 160ms var(--ease), display 160ms allow-discrete, overlay 160ms allow-discrete;
    }
    .shortcuts-pop:popover-open { opacity: 1; transform: translateY(0); }
    @starting-style {
      .shortcuts-pop:popover-open { opacity: 0; transform: translateY(6px); }
    }
    @media (min-width: 981px) {
      @supports (anchor-name: --a) {
        .shortcuts-pop {
          position-anchor: --shortcuts-btn;
          inset: auto;
          top: anchor(bottom);
          right: anchor(right);
          margin-top: 8px;
        }
      }
    }
    .shortcuts-pop h3 { margin: 0 0 10px; font-size: 13px; font-weight: 700; letter-spacing: -0.01em; }
    .shortcut-row { display: flex; justify-content: space-between; align-items: center; gap: 12px; padding: 5px 0; font-size: 12.5px; color: var(--muted); }
    .shortcut-row + .shortcut-row { border-top: 1px solid var(--line); }

    .toast {
      position: fixed; bottom: calc(24px + env(safe-area-inset-bottom)); left: 50%; transform: translateX(-50%) translateY(14px);
      padding: 9px 16px; border-radius: 99px; background: var(--inv-bg); color: var(--inv-ink);
      font-size: 13px; font-weight: 600; opacity: 0; pointer-events: none; z-index: 60;
      display: inline-flex; align-items: center; gap: 10px; max-width: calc(100vw - 24px);
      transition: opacity 180ms var(--ease), transform 180ms var(--ease), display 180ms allow-discrete;
    }
    .toast.show { opacity: 1; transform: translateX(-50%) translateY(0); }
    .toast.actionable { pointer-events: auto; }
    .toast button {
      border: 1px solid color-mix(in srgb, var(--inv-ink) 30%, transparent);
      background: transparent; color: var(--inv-ink); font: inherit; font-size: 12px;
      font-weight: 600; padding: 3px 9px; border-radius: 99px; cursor: pointer;
    }
    @starting-style {
      .toast.show { opacity: 0; transform: translateX(-50%) translateY(14px); }
    }
    .mobile-search { display: none; }

    @media (max-width: 980px) {
      .nav { grid-template-columns: auto 1fr auto; padding: 10px 14px; gap: 8px; }
      .nav-left a[href*="onenomad"], #shortcutsTrig { display: none; }
      .cmd-trig { min-width: 0; width: 100%; max-width: 280px; justify-self: center; gap: 10px; padding: 7px 10px 7px 13px; }
      .grid, .grid.cols2, .col-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .grid.list-view .card-body { flex-direction: column; align-items: flex-start; gap: 4px; }
      .grid.list-view .card-title { min-width: 0; max-width: 100%; white-space: normal; }
    }
    @media (max-width: 680px) {
      .nav { display: flex; justify-content: space-between; align-items: center; padding: 10px 12px; gap: 6px; overflow: hidden; }
      .nav-left { gap: 4px; min-width: 0; }
      .nav-right { gap: 4px; flex: none; }
      .nav .npill { padding: 6px 9px; font-size: 12px; }
      .cmd-trig, .nav-left a[href*="onenomad"], #submitNavBtn, #surpriseBtn, #shortcutsTrig, #col2, #col3 { display: none; }
      .seg .mobile-only-seg { display: inline-flex; }
      .hero { padding: 30px 16px 18px; }
      .hero p { font-size: 14px; margin: 10px auto 18px; }
      .suggestions { display: none; }
      .toolbar, .grid-wrap, .refine, .shell { padding-left: 16px; padding-right: 16px; }
      .grid, .grid.cols2, .col-grid { grid-template-columns: 1fr; }
      article.card { aspect-ratio: auto; min-height: 180px; }
      .card-actions { opacity: 1; transform: none; }
      .grid.list-view article.card {
        display: grid; grid-template-columns: 38px minmax(0, 1fr) auto; grid-template-areas: "fav body acts" "meta meta meta";
        align-items: start; gap: 10px 12px; padding: 14px;
      }
      .grid.list-view .fav { grid-area: fav; }
      .grid.list-view .card-body { grid-area: body; flex-direction: column; align-items: flex-start; gap: 3px; width: 100%; }
      .grid.list-view .card-title { min-width: 0; max-width: 100%; white-space: normal; font-size: 14.5px; }
      .grid.list-view .card-desc { -webkit-line-clamp: 2; }
      .grid.list-view .card-meta { grid-area: meta; flex-wrap: wrap; }
      .grid.list-view .card-actions { grid-area: acts; margin-left: 0; gap: 4px; }
      .grid.list-view .fab { width: 28px; height: 28px; font-size: 12px; }
      .m-body { padding: 16px; }
      .shortcuts-pop { inset: auto 12px calc(72px + env(safe-area-inset-bottom)) auto; }
      .mobile-search {
        display: flex; position: fixed; bottom: calc(12px + env(safe-area-inset-bottom)); left: 16px; right: 16px; z-index: 35;
        align-items: center; justify-content: space-between; padding: 12px 18px; border-radius: 99px;
        background: color-mix(in srgb, var(--surface) 88%, transparent); backdrop-filter: blur(14px);
        border: 1px solid var(--line-strong); box-shadow: 0 10px 30px rgba(0,0,0,0.2);
        color: var(--muted); font: inherit; font-size: 14px; cursor: pointer;
      }
      .toast { bottom: calc(74px + env(safe-area-inset-bottom)); }
      footer.site-footer { padding-bottom: calc(80px + env(safe-area-inset-bottom)); }
    }
    @media (max-width: 390px) {
      .nav { padding: 8px 10px; gap: 4px; }
      .brand-mark { width: 26px; height: 26px; margin-right: 2px; }
      .nav-left { gap: 2px; }
      .nav .npill { padding: 6px 7px; font-size: 11.5px; }
      #themeBtn { padding: 6px; }
      .toolbar, .grid-wrap, .refine, .shell { padding-left: 12px; padding-right: 12px; }
    }
    @media (prefers-reduced-transparency: reduce) {
      .nav, .mobile-search { backdrop-filter: none; background: var(--bg); }
      .mobile-search { background: var(--surface); }
      dialog::backdrop, dialog[open]::backdrop { backdrop-filter: none; background: rgba(0,0,0,0.68); }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { transition: none !important; animation: none !important; scroll-behavior: auto !important; }
      .scroll-progress { display: none; }
    }
__DIRECTORY_CSS__
  </style>
</head>
<body>
  <a class="skip-link" href="#mainContent">Skip to content</a>
  <div class="scroll-progress" aria-hidden="true"></div>

  <nav class="nav" aria-label="Primary">
    <div class="nav-left">
      <a class="wordmark" href="./">Products</a>
      <button type="button" class="npill active" data-view-tab="catalog">Catalog</button>
      <button type="button" class="npill" data-view-tab="collections">Collections</button>
      <button type="button" class="npill" data-view-tab="saved" id="savedNav">Saved (0)</button>
      <a class="npill" href="https://aamirmanisa.github.io/onenomad/">One Nomad ↗</a>
    </div>
    <button type="button" class="cmd-trig" id="cmdBtn"><span>Search BIFL catalog…</span><kbd class="kbd">⌘K</kbd></button>
    <div class="nav-right">
      <button type="button" class="npill" id="shortcutsTrig" popovertarget="shortcutsPop" aria-label="Keyboard shortcuts" title="Keyboard shortcuts">?</button>
      <button type="button" class="npill" id="themeBtn" aria-label="Toggle color scheme" title="Toggle theme"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor"/></svg></button>
      <button type="button" class="npill" id="submitNavBtn">+ Submit</button>
      <button type="button" class="cta" id="surpriseBtn">Random</button>
    </div>
  </nav>

  <section class="hero" id="heroSec">
    <div class="intro">
    <span class="edition">Buy it for life   /   Field guide</span>
    <h1>Goods worth keeping.</h1>
    <p id="heroSub">Loading buy-it-for-life gear, heritage brands, and workshop tools…</p>
    <form class="prompt-bar" id="heroForm">
      <input id="heroQ" type="search" placeholder="Search products or brands…" autocomplete="off" aria-label="Search catalog">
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
    </div>
    <div class="illustration"><svg viewBox="0 0 470 290" aria-hidden="true"><circle cx="237" cy="143" r="120" fill="#f7bb54"/>
<g stroke="#302319" stroke-width="3" stroke-linejoin="round">
<ellipse cx="237" cy="247" rx="159" ry="17" fill="#302319"/>
<path fill="#dc481d" fill-rule="evenodd" d="M112 127H54Q32 127 44 143L107 170H355L421 142Q432 127 411 127H112M105 137H61L105 152ZM365 137H405L365 152Z"/>
<path fill="#b83514" d="M94 118L105 210Q110 249 230 249T357 210L369 118Z"/>
<path fill="#ed5723" stroke="none" d="M97 126L109 206Q115 239 230 239L280 237L290 126Z"/>
<ellipse cx="231" cy="119" rx="141" ry="43" fill="#702619"/>
<ellipse cx="231" cy="113" rx="143" ry="42" fill="#ff7435"/>
<ellipse cx="231" cy="107" rx="124" ry="34" fill="#ff8b47"/>
<ellipse cx="231" cy="102" rx="102" ry="27" fill="#ff9e53"/>
<ellipse cx="231" cy="98" rx="77" ry="20" fill="#ffb364"/>
<path fill="#302319" d="M205 75L213 96Q231 104 249 96L257 75Z"/>
<ellipse cx="231" cy="74" rx="26" ry="9" fill="#eee3c7"/>
<path stroke="#ffe6a4" fill="none" stroke-width="5" d="M123 148l6 52q1 11 16 16M153 219l13 4"/>
<path stroke-width="1" d="M61 62V27M401 62V27M61 39H401M55 45l12 -12M395 45l12 -12"/>
</g><path stroke="#582019" opacity=".65" d="M287 154l-8 72"/><path stroke="#582019" opacity=".65" d="M292 154l-8 72"/><path stroke="#582019" opacity=".65" d="M297 154l-8 72"/><path stroke="#582019" opacity=".65" d="M302 154l-8 72"/><path stroke="#582019" opacity=".65" d="M307 154l-8 72"/><path stroke="#582019" opacity=".65" d="M312 154l-8 72"/><path stroke="#582019" opacity=".65" d="M317 154l-8 72"/><path stroke="#582019" opacity=".65" d="M322 154l-8 72"/><path stroke="#582019" opacity=".65" d="M327 154l-8 72"/><path stroke="#582019" opacity=".65" d="M332 154l-8 72"/></svg></div>
  </section>

  <section class="shell collections-sec" id="collectionsSec" hidden>
    <h2 style="margin:8px 0 4px;font-size:24px;letter-spacing:-0.03em">Curated BIFL Collections</h2>
    <p style="margin:0;color:var(--muted);font-size:14px">Quick-jump shelves across the catalog.</p>
    <div class="col-grid" id="colGrid"></div>
  </section>

  <div id="dirWrap">
    <aside class="rail"><h2>Categories</h2><div class="pills" id="catPills" role="group" aria-label="Filter by category"></div></aside>
    <select id="jump" aria-label="Categories"></select>
    <div class="toolbar">
      <div class="bar-right">
        <span id="countTxt" aria-live="polite">0 items</span>
        <span class="saved-actions" id="savedActions" hidden>
          <button type="button" class="npill" id="exportSavedBtn">Copy saved MD</button>
          <button type="button" class="npill" id="exportJsonBtn">Export JSON</button>
          <button type="button" class="npill" id="importJsonBtn">Import JSON</button>
          <input type="file" id="importJsonFile" accept="application/json,.json" hidden>
        </span>
        <div class="seg" role="group" aria-label="Grid density">
          <button type="button" id="colCards" class="mobile-only-seg active">Cards</button>
          <button type="button" id="col2">2 col</button>
          <button type="button" id="col3" class="active">3 col</button>
          <button type="button" id="colList">List</button>
        </div>
        <button type="button" class="npill" id="refineBtn" aria-expanded="false" aria-controls="refinePanel">Filters</button>
        <div class="tools">
          <button id="shuffle">Shuffle</button>
          <button id="shareView">Copy view link</button>
          <button id="pinSearch" hidden>Save search</button>
          <button id="resetBtn" hidden>Reset filters</button>
        </div>
        <div class="tools" id="pins"></div>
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

      </div>
    </div>

    <main class="grid-wrap" id="mainContent">
      <div class="grid" id="grid" aria-live="polite"></div>
      <div class="load-wrap"><button type="button" class="cta" id="moreBtn" hidden>Show more</button></div>
    </main>
  </div>

  <footer class="site-footer">
    <div class="foot-row">
      <span>Built directly from <code>README.md</code> · Zero ads, zero affiliate links.</span>
      <div style="display:flex;gap:14px;flex-wrap:wrap;align-items:center">
        <button type="button" class="foot-link-btn" popovertarget="shortcutsPop">Shortcuts (?)</button>
        <a href="llms.txt">llms.txt</a>
        <a href="feed.xml">RSS</a>
        <a href="https://aamirmanisa.github.io/onenomad/">One Nomad</a>
        <a href="https://github.com/aamirmanisa/Products">GitHub</a>
        <a href="https://github.com/aamirmanisa/Products/blob/main/CONTRIBUTING.md">Contributing</a>
        <a href="https://github.com/aamirmanisa/Products/blob/main/DESIGN.md">DESIGN.md</a>
      </div>
    </div>
    <div class="ghost-word" aria-hidden="true">Products</div>
  </footer>

  <div id="shortcutsPop" popover class="shortcuts-pop" aria-label="Keyboard shortcuts">
    <h3>Keyboard shortcuts</h3>
    <div class="shortcut-row"><span>Quick search</span><kbd class="kbd">⌘K</kbd></div>
    <div class="shortcut-row"><span>Focus filter bar</span><kbd class="kbd">/</kbd></div>
    <div class="shortcut-row"><span>Prev / Next in modal</span><kbd class="kbd">← / →</kbd></div>
    <div class="shortcut-row"><span>Random item</span><kbd class="kbd">R</kbd></div>
    <div class="shortcut-row"><span>Toggle shortcuts</span><kbd class="kbd">?</kbd></div>
    <div class="shortcut-row"><span>Close dialog / popover</span><kbd class="kbd">Esc</kbd></div>
  </div>

  <button type="button" class="mobile-search" id="mobileCmd"><span>Search Products…</span><kbd class="kbd">⌘K</kbd></button>

  <dialog class="cmd" id="cmdModal" aria-label="Quick search">
    <div class="cmd-bar">
      <input class="cmd-input" id="cmdInput" aria-label="Quick search" placeholder="Jump to any product, brand, or category…" autocomplete="off">
      <button type="button" class="npill cmd-ai-btn" id="cmdAiBtn" hidden>Ask AI</button>
    </div>
    <div class="cmd-ai-out" id="cmdAiOut" hidden></div>
    <div class="cmd-list" id="cmdList"></div>
    <div class="cmd-foot"><span>↑↓ navigate</span><span>↵ open</span><span>esc close</span></div>
  </dialog>

  <dialog id="detailModal" aria-labelledby="dTitle">
    <div class="m-head">
      <div style="display:flex;gap:6px"><button type="button" class="npill" id="prevBtn">← Prev</button><button type="button" class="npill" id="nextBtn">Next →</button></div>
      <div style="display:flex;gap:6px;flex-wrap:wrap"><button type="button" class="npill" id="dShare">Share</button><button type="button" class="npill" id="dSave">Save</button><a class="cta" id="dVisit" target="_blank" rel="noopener noreferrer">View item ↗</a><button type="button" class="npill" id="dClose" aria-label="Close">✕</button></div>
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
    const IDB_NAME = "products-db";
    const IDB_STORE = "prefs";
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
    const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)");

    try { const r = JSON.parse(localStorage.getItem(SAVED_KEY) || "[]"); if (Array.isArray(r)) savedSet = new Set(r); } catch (_) {}

    function withVT(fn) {
      if (typeof document.startViewTransition === "function" && !reduceMotion.matches) {
        try { document.startViewTransition(fn); return; } catch (_) {}
      }
      fn();
    }

    function openIDB() {
      return new Promise((resolve, reject) => {
        if (!("indexedDB" in window)) return reject(new Error("no-idb"));
        const req = indexedDB.open(IDB_NAME, 1);
        req.onupgradeneeded = () => {
          const db = req.result;
          if (!db.objectStoreNames.contains(IDB_STORE)) db.createObjectStore(IDB_STORE);
        };
        req.onsuccess = () => resolve(req.result);
        req.onerror = () => reject(req.error);
      });
    }

    async function syncSavedToIDB(arr) {
      try {
        const db = await openIDB();
        const tx = db.transaction(IDB_STORE, "readwrite");
        tx.objectStore(IDB_STORE).put(arr, "saved");
      } catch (_) {}
    }

    async function loadSavedFromIDB() {
      try {
        const db = await openIDB();
        return await new Promise((resolve) => {
          const tx = db.transaction(IDB_STORE, "readonly");
          const req = tx.objectStore(IDB_STORE).get("saved");
          req.onsuccess = () => resolve(Array.isArray(req.result) ? req.result : null);
          req.onerror = () => resolve(null);
        });
      } catch (_) {
        return null;
      }
    }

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
    function toast(m, actionLabel, onAction) {
      toastEl.replaceChildren();
      toastEl.classList.toggle("actionable", Boolean(actionLabel && onAction));
      const span = document.createElement("span");
      span.textContent = m;
      toastEl.appendChild(span);
      if (actionLabel && onAction) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.textContent = actionLabel;
        btn.onclick = () => { toastEl.classList.remove("show"); onAction(); };
        toastEl.appendChild(btn);
      }
      toastEl.classList.add("show");
      clearTimeout(toastT);
      toastT = setTimeout(() => toastEl.classList.remove("show"), actionLabel ? 6000 : 1800);
    }

    const colorOf = (s) => GLOW[[...s].reduce((a, c) => a + c.charCodeAt(0), 0) % GLOW.length];
    const savePersist = () => {
      const arr = [...savedSet];
      try { localStorage.setItem(SAVED_KEY, JSON.stringify(arr)); } catch (_) {}
      syncSavedToIDB(arr);
      document.getElementById("savedNav").textContent = `Saved (${savedSet.size})`;
    };

    function getMonogram(title) {
      const clean = (title || "?").replace(/^the\s+/i, "").trim();
      const parts = clean.split(/[\s\-_/]+/).filter(Boolean);
      if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
      return (clean[0] || "?").toUpperCase();
    }

    function makeFav(it, size = 38) {
      const d = document.createElement("div");
      d.className = "fav";
      d.setAttribute("aria-hidden", "true");
      d.style.width = d.style.height = `${size}px`;
      d.style.fontSize = size >= 44 ? "16px" : size <= 32 ? "11.5px" : "13px";
      const clr = colorOf(it.h || it.c || it.t);
      d.style.color = clr;
      d.style.background = `color-mix(in srgb, ${clr} 14%, var(--bg))`;
      d.style.borderColor = `color-mix(in srgb, ${clr} 28%, var(--line))`;
      d.textContent = getMonogram(it.t);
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
      const el = document.getElementById("catPills"); el.replaceChildren(); jump.replaceChildren();
      [["", allItems.length], ...categories.map(c => [c, counts.get(c)||0])].forEach(([cat, cnt]) => {
        const b = document.createElement("button"); b.type = "button";
        b.className = "cpill" + (cat === activeCat ? " active" : "");
        const n = document.createElement("span"); n.textContent = cat || "All";
        const c = document.createElement("span"); c.className = "cnt"; c.textContent = cnt;
        b.append(n, c);
        b.onclick = () => withVT(() => { activeCat = cat; activeSub = ""; renderCats(); populateSubs(); apply(); });
        const selected = b.classList.contains("active");
        b.setAttribute("aria-pressed", String(selected));
        jump.add(new Option(n.textContent + " (" + c.textContent + ")", n.textContent, false, selected));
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
        b.onclick = () => withVT(() => {
          activeCat = ""; activeKind = ""; activeRetailer = ""; activeSub = "";
          document.getElementById("kindSelect").value = ""; document.getElementById("retailerSelect").value = "";
          col.apply();
          setTab("catalog", false); renderCats(); populateSubs(); apply();
        });
        el.appendChild(b);
      });
    }

    const jump = document.getElementById("jump");
    const rail = document.querySelector(".pills");
    jump.onchange = () => rail.children[jump.selectedIndex].click();

    const pinKey = location.pathname + ":searches";
    const pinButton = document.getElementById("pinSearch");
    const shareButton = document.getElementById("shareView");
    const shuffle = document.getElementById("shuffle");
    let pins = [];
    try {
      const stored = JSON.parse(localStorage.getItem(pinKey));
      if (Array.isArray(stored)) pins = stored.filter(x => typeof x === "string" && x.startsWith("?"));
    } catch {}

    function updateTools() {
      const query = location.search;
      const saved = viewTab === "saved";
      shareButton.hidden = saved;
      pinButton.hidden = saved || !query || pins.includes(query);
      shuffle.hidden = filtered.length < 2;
      const list = document.getElementById("pins");
      list.replaceChildren();
      for (const search of pins) {
        const chip = document.createElement("span");
        chip.className = "pin";
        const link = document.createElement("a");
        link.href = search;
        link.textContent = [...new URLSearchParams(search).values()].join(" · ");
        const remove = document.createElement("button");
        remove.textContent = "×";
        remove.setAttribute("aria-label", "Forget search " + link.textContent);
        remove.onclick = () => storePins(pins.filter(x => x !== search));
        chip.append(link, remove);
        list.append(chip);
      }
    }

    function storePins(next) {
      try {
        localStorage.setItem(pinKey, JSON.stringify(next));
        pins = next;
        updateTools();
      } catch { toast("Browser storage unavailable"); }
    }
    pinButton.onclick = () => storePins([...pins, location.search]);
    shareButton.onclick = async () => {
      try {
        await navigator.clipboard.writeText(location.href);
        toast("View link copied");
      } catch { toast("Copy the address from your browser"); }
    };
    shuffle.onclick = () => {
      for (let i = filtered.length - 1; i > 0; i--) {
        const j = Math.floor(Math.random() * (i + 1));
        [filtered[i], filtered[j]] = [filtered[j], filtered[i]];
      }
      render(true);
      toast("Shuffled this view once");
    };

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
      updateTools();
      if (reset) shown = PAGE_SIZE;
      const slice = filtered.slice(0, shown);
      const grid = document.getElementById("grid"); grid.replaceChildren();
      if (!slice.length) {
        const div = document.createElement("div"); div.className = "empty";
        div.textContent = viewTab === "saved" && !savedSet.size
          ? "No saved items yet. Select ☆ to build your wishlist, or import a JSON backup."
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

          const metaEl = document.createElement("div"); metaEl.className = "card-meta";
          const cTag = document.createElement("span"); cTag.className = "pill-tag pill-accent"; cTag.textContent = it.s || it.c;
          metaEl.appendChild(cTag);
          if (it.k === "Brands") {
            const bt = document.createElement("span"); bt.className = "pill-tag pill-brass"; bt.textContent = "Brand"; metaEl.appendChild(bt);
          } else {
            const rt = document.createElement("span"); rt.className = "pill-tag"; rt.textContent = it.r; metaEl.appendChild(rt);
          }
          if (it.o) {
            const ot = document.createElement("span"); ot.className = "pill-tag"; ot.textContent = it.o; metaEl.appendChild(ot);
          }
          const dom = document.createElement("span"); dom.className = "domain"; dom.textContent = it.h;
          metaEl.appendChild(dom);

          card.append(glow, head, body, metaEl);
          card.onclick = () => openDetail(idx);
          card.onkeydown = e => { if (e.target !== card) return; if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openDetail(idx); } };
          frag.appendChild(card);
        });
        grid.appendChild(frag);
      }
      document.getElementById("countTxt").textContent = `${filtered.length.toLocaleString()} ${filtered.length === 1 ? "item" : "items"}`;
      document.getElementById("moreBtn").hidden = shown >= filtered.length;
      const hasF = Boolean(activeQ || activeCat || activeKind || activeRetailer || activeSub || activeSort !== "diverse");
      document.getElementById("resetBtn").hidden = !hasF;
      document.getElementById("savedActions").hidden = viewTab !== "saved";
      document.getElementById("exportSavedBtn").hidden = savedSet.size === 0;
      document.getElementById("exportJsonBtn").hidden = savedSet.size === 0;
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
      document.getElementById("dShare").onclick = async () => {
        const payload = { title: it.t, text: `${it.t} — ${it.d}`, url: it.u };
        if (typeof navigator.share === "function") {
          try { await navigator.share(payload); return; } catch (err) { if (err && err.name === "AbortError") return; }
        }
        try { await navigator.clipboard.writeText(it.u); toast("Copied link"); } catch (_) { toast(it.h); }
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

    function setTab(t, useTransition = true) {
      const run = () => {
        viewTab = t;
        document.querySelectorAll("[data-view-tab]").forEach(b => b.classList.toggle("active", b.dataset.viewTab === t));
        document.getElementById("collectionsSec").hidden = t !== "collections";
        document.getElementById("dirWrap").hidden = t === "collections";
        document.getElementById("heroSec").hidden = t === "collections";
        if (t !== "collections") apply(); else syncURL();
      };
      if (useTransition) withVT(run); else run();
    }

    function openCmd() {
      const m = document.getElementById("cmdModal");
      document.getElementById("cmdInput").value = "";
      document.getElementById("cmdAiOut").hidden = true;
      document.getElementById("cmdAiOut").textContent = "";
      renderCmd("");
      m.showModal();
      document.getElementById("cmdInput").focus();
    }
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

    // Built-in on-device Browser AI hook (Chrome Prompt API)
    if ("LanguageModel" in window) {
      const aiBtn = document.getElementById("cmdAiBtn");
      const aiOut = document.getElementById("cmdAiOut");
      aiBtn.hidden = false;
      aiBtn.onclick = async () => {
        const q = document.getElementById("cmdInput").value.trim() || "What are the best durable starter items here?";
        const context = (cmdResults.length ? cmdResults : allItems.slice(0, 12))
          .slice(0, 10)
          .map(x => `- ${x.t} (${x.c}, ${x.r}${x.o ? ", " + x.o : ""}): ${x.d}`)
          .join("\n");
        aiOut.hidden = false;
        aiOut.textContent = "Thinking locally…";
        try {
          const session = await window.LanguageModel.create();
          const answer = await session.prompt(
            `You are a concise buy-it-for-life catalog assistant. Based only on these catalog items:\n${context}\n\nQuestion: ${q}\nReply in 2-3 short sentences.`
          );
          aiOut.textContent = answer;
          if (typeof session.destroy === "function") session.destroy();
        } catch (err) {
          aiOut.textContent = "On-device AI is unavailable right now.";
        }
      };
    }

    // WebMCP Adapter (read-only JSON-Schema tools)
    const PRODUCTS_TOOLS = [
      {
        name: "search_products",
        description: "Search the Buy It For Life catalog by keyword, brand, category, or origin.",
        inputSchema: {
          type: "object",
          properties: {
            query: { type: "string", description: "Search keywords" },
            limit: { type: "integer", description: "Max results (default 10)", minimum: 1, maximum: 50 },
          },
          required: ["query"],
        },
        execute: async ({ query = "", limit = 10 } = {}) => {
          const terms = String(query).toLowerCase().trim().split(/\s+/).filter(Boolean);
          const cap = Math.min(50, Math.max(1, Number(limit) || 10));
          return allItems.filter(x => {
            const h = `${x.t} ${x.d} ${x.c} ${x.k} ${x.s} ${x.o} ${x.r} ${x.h}`.toLowerCase();
            return terms.every(t => h.includes(t));
          }).slice(0, cap);
        },
      },
      {
        name: "filter_category",
        description: "List products in a specific catalog category.",
        inputSchema: {
          type: "object",
          properties: {
            category: { type: "string", description: "Category name (e.g. Kitchen, Tools, Home)" },
          },
          required: ["category"],
        },
        execute: async ({ category = "" } = {}) => {
          const c = String(category).toLowerCase().trim();
          return allItems.filter(x => x.c.toLowerCase() === c);
        },
      },
      {
        name: "get_saved_items",
        description: "Return all items currently saved/bookmarked by the user.",
        inputSchema: { type: "object", properties: {} },
        execute: async () => allItems.filter(x => savedSet.has(x.u)),
      },
      {
        name: "get_random_product",
        description: "Return a single random buy-it-for-life item from the catalog.",
        inputSchema: { type: "object", properties: {} },
        execute: async () => (allItems.length ? allItems[Math.floor(Math.random() * allItems.length)] : null),
      },
    ];
    window.__PRODUCTS_TOOLS__ = PRODUCTS_TOOLS;
    const modelCtx = document.modelContext || navigator.modelContext;
    if (modelCtx && typeof modelCtx.registerTool === "function") {
      PRODUCTS_TOOLS.forEach(tool => {
        try { modelCtx.registerTool(tool); } catch (_) {}
      });
    }

    document.querySelectorAll("[data-view-tab]").forEach(b => b.onclick = () => setTab(b.dataset.viewTab));
    document.querySelectorAll("[data-tab]").forEach(b => b.onclick = () => {
      curTab = b.dataset.tab; document.querySelectorAll("[data-tab]").forEach(x => x.classList.toggle("active", x === b)); renderTab(filtered[curIdx]);
    });
    document.querySelectorAll(".sug").forEach(b => b.onclick = () => withVT(() => { activeQ = b.dataset.q; document.getElementById("heroQ").value = activeQ; apply(); }));
    document.getElementById("heroForm").onsubmit = e => { e.preventDefault(); activeQ = document.getElementById("heroQ").value; apply(); };
    document.getElementById("heroQ").oninput = e => { activeQ = e.target.value; apply(); };
    document.getElementById("clearQ").onclick = () => withVT(() => { activeQ = ""; document.getElementById("heroQ").value = ""; apply(); });
    document.getElementById("kindSelect").onchange = e => withVT(() => { activeKind = e.target.value; apply(); });
    document.getElementById("retailerSelect").onchange = e => withVT(() => { activeRetailer = e.target.value; apply(); });
    document.getElementById("subSelect").onchange = e => withVT(() => { activeSub = e.target.value; apply(); });
    document.getElementById("sortSelect").onchange = e => withVT(() => { activeSort = e.target.value; apply(); });
    document.getElementById("refineBtn").onclick = () => { const p = document.getElementById("refinePanel"); p.hidden = !p.hidden; document.getElementById("refineBtn").setAttribute("aria-expanded", String(!p.hidden)); };
    document.getElementById("moreBtn").onclick = () => { shown += PAGE_SIZE; render(false); };
    document.getElementById("resetBtn").onclick = () => withVT(() => {
      activeQ = ""; activeCat = ""; activeKind = ""; activeRetailer = ""; activeSub = ""; activeSort = "diverse";
      document.getElementById("heroQ").value = ""; document.getElementById("kindSelect").value = "";
      document.getElementById("retailerSelect").value = ""; document.getElementById("sortSelect").value = "diverse";
      renderCats(); populateSubs(); apply();
      document.getElementById("catPills").scrollLeft = 0;
    });
    document.getElementById("exportSavedBtn").onclick = async () => {
      const md = allItems.filter(x => savedSet.has(x.u)).map(x => `- [${x.t}](${x.u}) — ${x.d}`).join("\n");
      try { await navigator.clipboard.writeText(md); toast(`Copied ${savedSet.size} items as Markdown`); } catch (_) {}
    };
    document.getElementById("exportJsonBtn").onclick = () => {
      const urls = [...savedSet];
      const payload = JSON.stringify({ version: 1, exportedAt: new Date().toISOString(), saved: urls }, null, 2);
      const blob = new Blob([payload], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url; a.download = "products-saved.json";
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      toast(`Exported ${urls.length} saved items`);
    };
    document.getElementById("importJsonBtn").onclick = () => document.getElementById("importJsonFile").click();
    document.getElementById("importJsonFile").onchange = async e => {
      const file = e.target.files && e.target.files[0];
      e.target.value = "";
      if (!file) return;
      try {
        const parsed = JSON.parse(await file.text());
        const list = Array.isArray(parsed) ? parsed : Array.isArray(parsed && parsed.saved) ? parsed.saved : null;
        if (!list) throw new Error("Invalid format");
        const valid = list.filter(u => typeof u === "string" && u.startsWith("https://"));
        valid.forEach(u => savedSet.add(u));
        savePersist(); apply();
        toast(`Imported ${valid.length} items`);
      } catch (_) {
        toast("Invalid JSON bookmark file");
      }
    };

    const setDens = (mode) => withVT(() => {
      const g = document.getElementById("grid");
      g.classList.toggle("cols2", mode === "2"); g.classList.toggle("list-view", mode === "list");
      ["colCards","col2","col3","colList"].forEach(id => document.getElementById(id).classList.remove("active"));
      document.getElementById(mode === "2" ? "col2" : mode === "list" ? "colList" : "col3").classList.add("active");
      if (mode !== "list") document.getElementById("colCards").classList.add("active");
    });
    document.getElementById("colCards").onclick = () => setDens("3");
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
      const title = encodeURIComponent(`[Submit]: ${fd.get("title")}`);
      const body = encodeURIComponent(`- [${fd.get("title")}](${fd.get("url")}) — ${fd.get("desc")}\n\nCategory: ${fd.get("cat")}`);
      window.open(`https://github.com/aamirmanisa/Products/issues/new?template=product-submission.yml&labels=submission&title=${title}&body=${body}`, "_blank", "noopener,noreferrer");
      subM.close();
    };

    document.addEventListener("keydown", e => {
      const tag = document.activeElement && document.activeElement.tagName;
      const inInput = ["INPUT","TEXTAREA","SELECT"].includes(tag);
      const openDialog = document.querySelector("dialog[open]");
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") { e.preventDefault(); openCmd(); return; }
      if (openDialog && openDialog.id === "detailModal" && !inInput) {
        if (e.key === "ArrowLeft") { e.preventDefault(); openDetail(curIdx - 1); return; }
        if (e.key === "ArrowRight") { e.preventDefault(); openDetail(curIdx + 1); return; }
      }
      if (inInput || openDialog) return;
      if (e.key === "/") {
        e.preventDefault(); document.getElementById("heroQ").focus();
      } else if (e.key === "?") {
        e.preventDefault();
        const pop = document.getElementById("shortcutsPop");
        if (typeof pop.togglePopover === "function") pop.togglePopover();
        else pop.hidden = !pop.hidden;
      } else if (e.key.toLowerCase() === "r" && !e.metaKey && !e.ctrlKey && !e.altKey) {
        e.preventDefault(); openDetail(Math.floor(Math.random() * Math.max(1, filtered.length)));
      }
    });

    if ("serviceWorker" in navigator) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("sw.js").then(reg => {
          reg.addEventListener("updatefound", () => {
            const next = reg.installing;
            if (!next) return;
            next.addEventListener("statechange", () => {
              if (next.state === "installed" && navigator.serviceWorker.controller) {
                toast("Update available", "Reload", () => {
                  next.postMessage({ type: "SKIP_WAITING" });
                });
              }
            });
          });
        }).catch(() => {});
        let refreshing = false;
        navigator.serviceWorker.addEventListener("controllerchange", () => {
          if (refreshing) return;
          refreshing = true;
          location.reload();
        });
      });
    }

    fetch("data.json").then(r => r.json()).then(async data => {
      categories = data.categories; allItems = data.items; diverseItems = roundRobin(allItems);
      const idbSaved = await loadSavedFromIDB();
      if (idbSaved && idbSaved.length > 0 && savedSet.size === 0) {
        idbSaved.forEach(u => { if (typeof u === "string") savedSet.add(u); });
      }
      const brands = allItems.filter(x => x.k === "Brands").length;
      document.getElementById("heroSub").textContent = `${allItems.length.toLocaleString()} entries, including ${brands} brands, across ${categories.length} categories.`;
      savePersist(); readURL(); renderCats(); populateRetailers(); populateSubs(); renderCollections();
      setTab(viewTab, false);
    }).catch(() => { document.getElementById("heroSub").textContent = "Failed to load catalog data."; });
  </script>
</body>
</html>
"""


def main():
    css = (Path(ROOT) / "assets" / "directory.css").read_text(encoding="utf-8")
    categories, items = parse_readme()
    assert len(items) > 700, f"Unexpectedly few items: {len(items)}"
    assert all(x["u"].startswith("https://") for x in items), "Found non-HTTPS URL"
    brand_count = sum(1 for x in items if x["k"] == "Brands")

    data_json = json.dumps({"categories": categories, "items": items}, ensure_ascii=False, separators=(",", ":"))
    html_out = (
        HTML.replace("__JSONLD__", build_json_ld(categories, items))
        .replace("__ITEM_COUNT__", f"{len(items):,}")
        .replace("__CAT_COUNT__", str(len(categories)))
    )
    html_out = html_out.replace("__DIRECTORY_CSS__", css)
    digest = hashlib.sha256((data_json + "\n" + html_out).encode("utf-8")).hexdigest()[:12]
    cache_version = f"v2-{digest}"

    outputs = {
        "data.json": data_json,
        "index.html": html_out,
        "favicon.svg": FAVICON_SVG,
        "og-image.svg": build_og_image_svg(len(items), brand_count, len(categories)),
        "manifest.webmanifest": build_manifest(len(items), len(categories)),
        "sw.js": build_sw(cache_version),
        "llms.txt": build_llms_txt(categories, items),
        "llms-full.txt": build_llms_full_txt(categories, items),
        "robots.txt": f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n",
        "sitemap.xml": build_sitemap(categories),
        "feed.xml": build_feed(categories, items),
    }

    for name, content in outputs.items():
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
            f.write(content)

    with open(os.path.join(OUT_DIR, "favicon.ico"), "wb") as f:
        f.write(build_favicon_ico())

    extra_files = 1
    og_png_src = os.path.join(ROOT, "assets", "og-image.png")
    if os.path.isfile(og_png_src):
        shutil.copy2(og_png_src, os.path.join(OUT_DIR, "og-image.png"))
        extra_files += 1

    print(
        f"Built Products Directory ({cache_version}): {len(items)} items, {brand_count} brands "
        f"across {len(categories)} categories ({len(outputs) + extra_files} files in site/)"
    )


if __name__ == "__main__":
    main()
