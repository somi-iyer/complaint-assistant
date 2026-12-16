"""Zero-token checks for the v1 tools."""
import json

from src.tools import TOOL_SCHEMAS, run_tool
from src.tools.rights import _kb


def test_lookup_each_category():
    expected_options = {"late_or_no_delivery": {"refund", "compensation"},
                        "wrong_product": {"refund", "compensation"},
                        "damaged_or_defective": {"refund", "replacement_exchange", "repair", "compensation"}}
    for cat, opts in expected_options.items():
        r = run_tool("lookup_consumer_rights", {"category": cat})
        assert r["found"] and r["category"] == cat
        assert {o["remedy"] for o in r["options"]} == opts
        assert r["rights"] and r["shared"] and r["disclaimer"]
        assert all(e["verified"] for e in r["rights"] + r["shared"] + r["options"])


def test_lookup_not_found():
    for cat in ["unclear_or_out_of_scope", "landlord_dispute", ""]:
        r = run_tool("lookup_consumer_rights", {"category": cat})
        assert r["found"] is False and r["rights"] == r["options"] == r["shared"] == []


def test_lookup_skips_unverified(monkeypatch):
    kb = json.loads(json.dumps(_kb()))
    kb["categories"]["wrong_product"]["rights"][0]["verified"] = False
    monkeypatch.setattr("src.tools.rights._kb", lambda: kb)
    r = run_tool("lookup_consumer_rights", {"category": "wrong_product"})
    assert len(r["rights"]) == len(kb["categories"]["wrong_product"]["rights"]) - 1


def test_classify_valid_and_invalid():
    assert run_tool("classify_complaint", {"category": "wrong_product"}) == \
        {"valid": True, "category": "wrong_product", "secondary_category": None}
    r = run_tool("classify_complaint", {"category": "damaged_or_defective", "secondary_category": "late_or_no_delivery"})
    assert r["valid"] and r["secondary_category"] == "late_or_no_delivery"
    for args in [{"category": "broken"}, {"category": "wrong_product", "secondary_category": "wrong_product"},
                 {"category": "unclear_or_out_of_scope", "secondary_category": "wrong_product"}]:
        r = run_tool("classify_complaint", args)
        assert r["valid"] is False and "allowed_categories" in r


def test_run_tool_errors_and_schemas():
    assert "error" in run_tool("nope", {})
    assert "error" in run_tool("lookup_consumer_rights", {"wrong_arg": 1})
    assert {s["function"]["name"] for s in TOOL_SCHEMAS} == {"classify_complaint", "lookup_consumer_rights"}
