"""lookup_consumer_rights: plain dictionary lookup in data/rights_kb.json (verified entries only)."""
import json
from functools import lru_cache
from pathlib import Path

KB_PATH = Path(__file__).resolve().parents[2] / "data" / "rights_kb.json"


@lru_cache(maxsize=1)
def _kb() -> dict:
    return json.loads(KB_PATH.read_text(encoding="utf-8"))


def _verified(items):
    return [i for i in items if i.get("verified") is True]


def lookup_consumer_rights(category: str) -> dict:
    kb = _kb()
    cat = kb["categories"].get((category or "").strip())
    if cat is None:
        return {"found": False, "category": category, "rights": [], "options": [], "shared": [],
                "disclaimer": kb["disclaimer"]}
    return {"found": True, "category": category, "rights": _verified(cat["rights"]),
            "options": _verified(cat["options"]), "shared": _verified(kb["shared"]),
            "disclaimer": kb["disclaimer"]}
