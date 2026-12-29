#!/usr/bin/env python3
"""Build Directory static BIFL catalog site for Products from data/catalog.json."""
import datetime
import hashlib
import html as html_lib
import json
import os
from pathlib import Path
from catalog import CATEGORIES, read, score, browse
import re
import shutil
from urllib.parse import quote, urlparse

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "site")
SITE_URL = "https://aamirmanisa.github.io/Products/"
REPO_URL = "https://github.com/aamirmanisa/Products"
os.makedirs(OUT_DIR, exist_ok=True)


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


def parse_catalog():
    items = []
    for row in read():
        host = urlparse(row["url"]).netloc.lower().removeprefix("www.")
        category = row["category"]
        items.append({
            "id": row["id"], "t": row["title"], "u": row["url"],
            "d": row["description"], "c": category, "k": row["kind"],
            "s": row.get("section", ""), "o": row.get("origin", ""),
            "r": detect_retailer(host), "h": host,
            "department": CATEGORIES[category]["department"],
            "use": row.get("use", row["kind"]), "score": score(row),
            "review": row.get("review"),
        })
    return list(CATEGORIES), items


BRAND_FILES = (
    "favicon.svg", "favicon.ico", "apple-touch-icon.png",
    "icon-192.png", "icon-512.png", "og-image.png",
)


def publish_brand_assets() -> str:
    """Version shared images and icons together so cached URLs follow artwork changes."""
    digest = hashlib.sha256()
    for name in BRAND_FILES:
        source = Path(ROOT) / "assets" / name
        digest.update(source.read_bytes())
        shutil.copyfile(source, Path(OUT_DIR) / name)
    return digest.hexdigest()[:12]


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
                "name": "Products — The Product Museum",
                "url": SITE_URL,
                "description": f"Curated independent catalog of {len(items)} entries across {len(categories)} categories.",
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


def build_manifest(item_count: int, cat_count: int, brand_version: str) -> str:
    manifest = {
        "name": "Products — The Product Museum",
        "short_name": "Products",
        "description": f"{item_count:,} curated entries across {cat_count} categories.",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "theme_color": "#FAFAFA",
        "background_color": "#FAF8F4",
        "icons": [
            {"src": f"icon-{size}.png?v={brand_version}", "sizes": f"{size}x{size}", "type": "image/png"}
            for size in (192, 512)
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


def build_sw(cache_version: str, brand_version: str) -> str:
    return f"""/* Products Service Worker — Directory */
const CACHE_NAME = "products-{cache_version}";
const SHELL_ASSETS = [
  "./",
  "./index.html",
  "./favicon.svg?v={brand_version}",
  "./favicon.ico?v={brand_version}",
  "./apple-touch-icon.png?v={brand_version}",
  "./icon-192.png?v={brand_version}",
  "./icon-512.png?v={brand_version}",
  "./manifest.webmanifest",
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
        "# Products — The Product Museum",
        "",
        f"> A catalog of {len(items)} entries, {brands} brands, and workshop tools across {len(categories)} categories, built directly from data/catalog.json.",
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
        "# Products — Complete The Product Museum",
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
        "    <title>Products — The Product Museum</title>\n"
        f"    <link>{SITE_URL}</link>\n"
        f"    <description>{len(items)} entries and brands across {len(categories)} categories.</description>\n"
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
  <title>Products — The Product Museum</title>
  <meta name="description" content="An independent catalog of __ITEM_COUNT__ goods, supplies and brands across __CAT_COUNT__ categories.">
  <link rel="canonical" href="https://aamirmanisa.github.io/Products/">
  <link rel="manifest" href="manifest.webmanifest">
  <link rel="alternate" type="application/rss+xml" title="Products Feed" href="feed.xml">
  <meta property="og:title" content="Products — The Product Museum">
  <meta property="og:description" content="Discover __ITEM_COUNT__ goods, supplies and brands.">
  <meta property="og:type" content="website">
  <meta property="og:url" content="https://aamirmanisa.github.io/Products/">
  <meta property="og:site_name" content="Products">
  <meta property="og:image" content="https://aamirmanisa.github.io/Products/og-image.png?v=__BRAND__">
  <meta property="og:image:type" content="image/png">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="Products — Buy less. Choose better. Keep longer. A desk lamp and moka pot.">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="Products — The Product Museum">
  <meta name="twitter:description" content="Discover __ITEM_COUNT__ goods, supplies and brands.">
  <meta name="twitter:image" content="https://aamirmanisa.github.io/Products/og-image.png?v=__BRAND__">
  <meta name="twitter:image:alt" content="Products — Buy less. Choose better. Keep longer. A desk lamp and moka pot.">
  <link rel="icon" href="favicon.ico?v=__BRAND__" sizes="16x16 32x32 48x48">
  <link rel="icon" type="image/svg+xml" href="favicon.svg?v=__BRAND__" sizes="any">
  <link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png?v=__BRAND__">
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
    collections = json.loads((Path(ROOT) / "data/collections.json").read_text(encoding="utf-8"))
    plates = []
    for col in collections:
        art = (assets / "plates" / (col["key"] + ".svg")).read_text(encoding="utf-8")
        href = html_lib.escape(browse(**col["filters"])[len(SITE_URL):])
        plates.append(f'<a class="poster" href="{href}">{art}</a>')
    layout = layout.replace("__PLATES__", "".join(plates))
    app = (assets / "directory.js").read_text(encoding="utf-8")
    categories, items = parse_catalog()
    assert len(items) > 700, f"Unexpectedly few items: {len(items)}"
    assert all(x["u"].startswith("https://") for x in items), "Found non-HTTPS URL"
    brand_count = sum(1 for x in items if x["k"] == "Brands")

    brand_version = publish_brand_assets()
    data_json = json.dumps({"categories": categories, "items": items}, ensure_ascii=False, separators=(",", ":"))
    html_out = (
        HTML.replace("__JSONLD__", build_json_ld(categories, items))
        .replace("__BRAND__", brand_version)
        .replace("__ITEM_COUNT__", f"{len(items):,}")
        .replace("__CAT_COUNT__", str(len(categories)))
    )
    html_out = html_out.replace("__DIRECTORY_CSS__", css).replace("__LAYOUT__", layout).replace("__APP__", app)
    digest = hashlib.sha256((data_json + "\n" + html_out).encode("utf-8")).hexdigest()[:12]
    cache_version = f"v2-{digest}"

    outputs = {
        "data.json": data_json,
        "index.html": html_out,
        "manifest.webmanifest": build_manifest(len(items), len(categories), brand_version),
        "sw.js": build_sw(cache_version, brand_version),
        "llms.txt": build_llms_txt(categories, items),
        "llms-full.txt": build_llms_full_txt(categories, items),
        "robots.txt": f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}sitemap.xml\n",
        "sitemap.xml": build_sitemap(categories),
        "feed.xml": build_feed(categories, items),
    }

    for name, content in outputs.items():
        with open(os.path.join(OUT_DIR, name), "w", encoding="utf-8") as f:
            f.write(content)

    extra_files = len(BRAND_FILES)
    print(
        f"Built Products Directory ({cache_version}): {len(items)} items, {brand_count} brands "
        f"across {len(categories)} categories ({len(outputs) + extra_files} files in site/)"
    )


if __name__ == "__main__":
    main()
