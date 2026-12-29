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
  <meta name="description" content="A buy-it-for-life catalog of __ITEM_COUNT__ durable products, heritage brands, and workshop tools across __CAT_COUNT__ categories.">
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
__DIRECTORY_CSS__
  </style>
</head>
<body>
__LAYOUT__
  <script>
__APP__
  </script>
</body>
</html>
"""


def main():
    assets = Path(ROOT) / "assets"
    css = (assets / "directory.css").read_text(encoding="utf-8")
    layout = (assets / "layout.html").read_text(encoding="utf-8")
    app = (assets / "directory.js").read_text(encoding="utf-8")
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
    html_out = html_out.replace("__DIRECTORY_CSS__", css).replace("__LAYOUT__", layout).replace("__APP__", app)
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
