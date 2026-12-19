"""Zero-token shape checks for data/rights_kb.json (docs/data-design.md)."""
import json
from pathlib import Path
from urllib.parse import urlparse

KB = json.loads((Path(__file__).resolve().parents[1] / "data" / "rights_kb.json").read_text(encoding="utf-8"))
CATEGORIES = {"late_or_no_delivery", "wrong_product", "damaged_or_defective"}
REMEDIES = {"refund", "replacement_exchange", "repair", "cancellation", "compensation"}
ENTRY_FIELDS = {"id", "title", "summary", "source_name", "source_url", "verified", "last_checked"}
OFFICIAL = (".gov.in", ".nic.in")


def entries():
    yield from KB["shared"]
    for cat in KB["categories"].values():
        yield from cat["rights"]


def is_official(url):
    host = urlparse(url).hostname or ""
    return url.startswith("https://") and host.endswith(OFFICIAL)


def test_top_level():
    assert KB["disclaimer"]
    assert set(KB["categories"]) == CATEGORIES
    assert KB["known_gaps"]


def test_entries_have_fields_and_unique_ids():
    ids = [e["id"] for e in entries()]
    assert len(ids) == len(set(ids))
    for e in entries():
        assert set(e) == ENTRY_FIELDS, e["id"]
        assert isinstance(e["verified"], bool)
        assert is_official(e["source_url"]), e["id"]


def test_options_use_locked_remedies():
    for name, cat in KB["categories"].items():
        remedies = [o["remedy"] for o in cat["options"]]
        assert cat["rights"] and remedies, name
        assert len(remedies) == len(set(remedies)), name
        for o in cat["options"]:
            assert o["remedy"] in REMEDIES, (name, o["remedy"])
            assert o["note"] and o["source_name"] and isinstance(o["verified"], bool)
            assert is_official(o["source_url"]), (name, o["remedy"])
