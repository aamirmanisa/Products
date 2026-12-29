"""Fast regression tests for the museum's data, scoring and publishing contracts."""
import json
import unittest
from collections import Counter
from html.parser import HTMLParser
from urllib.parse import parse_qs, urlsplit
from xml.etree import ElementTree

from build_site import parse_catalog
from catalog import ROOT, WEIGHTS, read, score, serialize
from sync_stats import generate


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, name, attrs):
        if name == "a" and dict(attrs).get("class") == "poster":
            self.hrefs.append(dict(attrs)["href"])


class MuseumTests(unittest.TestCase):
    def test_catalog(self):
        rows = read()
        self.assertEqual(rows, json.loads(serialize(rows)))
        self.assertEqual([row["id"] for row in rows], [x["id"] for x in parse_catalog()[1]])
        pages = generate()
        actual = Counter()
        for name, text in pages.items():
            if name.startswith("categories/"):
                actual.update(line.split("](", 1)[1].split(")", 1)[0]
                              for line in text.splitlines() if line.startswith("- ["))
        self.assertEqual(actual, Counter(row["url"] for row in rows))

    def test_evidence(self):
        row = {"use": "Goods"}
        self.assertIsNone(score(row))
        row["review"] = {"date": "2026-12-28", "basis": "Researched", **{
            k: {"points": 4, "reason": "Fixture", "source": "https://example.com"}
            for k in WEIGHTS}}
        self.assertEqual(score(row), 80)
        with self.assertRaises(ValueError):
            score(dict(row, use="Consumables"))
        del row["review"]["Parts"]
        with self.assertRaises((KeyError, ValueError)):
            score(row)

    def test_plates(self):
        for svg in (ROOT / "assets").rglob("*.svg"):
            ElementTree.parse(svg)
        links = Links()
        links.feed((ROOT / "site/index.html").read_text(encoding="utf-8"))
        shelves = json.loads((ROOT / "data/collections.json").read_text(encoding="utf-8"))
        self.assertEqual(len(links.hrefs), len(shelves))
        for link, shelf in zip(links.hrefs, shelves):
            filters = {k: v[0] for k, v in parse_qs(urlsplit(link).query).items()}
            self.assertEqual(filters, shelf["filters"])
            self.assertTrue(any(
                item["c"] == filters["cat"] and
                item["s"] == filters.get("sub", item["s"]) and
                filters.get("q", "").lower() in str(item).lower()
                for item in parse_catalog()[1]))


if __name__ == "__main__":
    unittest.main()
