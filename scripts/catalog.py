"""Read and validate the editable, stable-ID museum records."""
import json
import re
from pathlib import Path
from urllib.parse import urlparse, urlencode

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/catalog.json"
SITE = "https://aamirmanisa.github.io/Products/"
CATEGORIES = json.loads((ROOT / "data/categories.json").read_text(encoding="utf-8"))
USES = ("Goods", "Consumables", "Unclassified")
WEIGHTS = {"Durability": 25, "Repairability": 20, "Materials": 15,
           "Long-term value": 15, "Warranty": 10, "Parts": 10, "Sustainability": 5}


def slug(name):
    return name.lower().replace(" ", "-")


def browse(**filters):
    return SITE + "?" + urlencode(filters)


def score(entry):
    review = entry.get("review")
    if review is None:
        return None
    from datetime import date
    date.fromisoformat(review["date"])
    if review["basis"] not in ("Researched", "Owner tested"):
        raise ValueError("Missing review basis")
    if entry.get("use") != "Goods":
        raise ValueError("Only reusable goods can be scored")
    total = 0
    for key, weight in WEIGHTS.items():
        evidence = review[key]
        value = evidence["points"]
        url = urlparse(evidence["source"])
        if (type(value) is not int or not 0 <= value <= 5 or url.scheme != "https"
                or not url.hostname or not evidence["reason"].strip()):
            raise ValueError(f"Invalid evidence for {key}")
        total += value * weight
    return total // 5


def validate(entries):
    seen = set()
    for entry in entries:
        key = entry["id"]
        if not re.fullmatch(r"pr-[0-9]+", key) or key in seen:
            raise ValueError(f"Invalid or repeated ID {key}")
        seen.add(key)
        if entry["category"] not in CATEGORIES or entry["kind"] not in ("Brands", "Products", "Sites"):
            raise ValueError(f"Unknown category or kind in {key}")
        if entry["kind"] == "Products" and entry.get("use") not in USES:
            raise ValueError(f"Missing use classification in {key}")
        for field in ("title", "description", "url", "section", "origin"):
            value = entry.get(field, "—")
            if not value.strip() or len(value.splitlines()) != 1 or value != value.strip():
                raise ValueError(f"Invalid {field} in {key}")
        url = urlparse(entry["url"])
        if (url.scheme != "https" or not url.hostname or re.search(r'[\s()<>]', entry["url"])
                or re.search(r'[\[\]<>]', entry["title"])):
            raise ValueError(f"Invalid title or URL in {key}")
        score(entry)


def read():
    entries = json.loads(SOURCE.read_text(encoding="utf-8"))
    validate(entries)
    return entries


def serialize(entries):
    validate(entries)
    return "[\n" + ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in entries) + "\n]\n"
