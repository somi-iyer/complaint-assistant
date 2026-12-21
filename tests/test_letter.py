"""Zero-token checks of the complaint letter template and its use in the v2 agent (mock model)."""
import json

import pytest

from src.agent import v1
from src.agent.v2 import LETTER_HEADING, run_agent
from src.llm.provider import LLMResponse, MockProvider
from src.tools import TOOL_SCHEMAS, run_tool
from src.tools.letter import check_details, draft_complaint_letter

MSG = "I ordered blue shoes but got brown sandals. Order number SH-1. I want a refund. Write a letter."


def test_details_kept_only_if_the_consumer_wrote_them():
    details = {"item_ordered": "Blue Shoes", "item_received": "a red bag", "order_number": "SH-1", "order_date": ""}
    assert check_details(details, MSG) == {"item_ordered": "Blue Shoes", "order_number": "SH-1"}
    assert check_details("not a dict", MSG) == {}


def test_letter_fills_template_and_leaves_blanks():
    out = draft_complaint_letter(["wrong_product"], "refund", ["refund", "compensation"],
                                 {"item_ordered": "blue shoes", "item_received": "brown sandals",
                                  "order_number": "SH-9"}, MSG)
    letter = out["letter"]
    assert "for the following item: blue shoes." in letter and "I received brown sandals instead." in letter
    assert "[order number]" in letter and "SH-9" not in letter  # not in the message: blank
    assert "I request a refund" in letter and "[order date]" in letter
    assert "Rules 4(4), 4(5)" in letter  # grievance officer source, word for word from the KB
    assert out["blanks"] == ["order_number", "order_date"] and "Proof of payment" in out["attach"]


def test_unstated_remedy_lists_only_kb_options():
    letter = draft_complaint_letter(["late_or_no_delivery"], "unstated", ["refund", "compensation"])["letter"]
    assert "I request [choose: a refund or compensation]" in letter and "replacement" not in letter


def test_two_categories_and_attachments():
    out = draft_complaint_letter(["late_or_no_delivery", "damaged_or_defective"], "replacement_exchange", [])
    assert "promised delivery date" in out["letter"] and "damaged or does not work" in out["letter"]
    assert any("tracking page" in a for a in out["attach"]) and any("unboxing" in a for a in out["attach"])


def test_no_letter_without_a_real_category():
    assert "error" in draft_complaint_letter(["unclear_or_out_of_scope"], "refund", [])


def test_letter_tool_is_not_offered_to_the_model():
    assert "draft_complaint_letter" not in json.dumps(TOOL_SCHEMAS)
    assert "letter" in run_tool("draft_complaint_letter", {"categories": ["wrong_product"], "remedy": "refund",
                                                            "available": ["refund"]})


@pytest.fixture
def mock_parts(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "mock")
    monkeypatch.setenv("USAGE_LOG_PATH", str(tmp_path / "usage.jsonl"))
    real = MockProvider._call

    def use(parts):
        monkeypatch.setattr(MockProvider, "_call", lambda self, m, t, tool_choice=None: real(self, m, t, tool_choice)
                            if t else LLMResponse(json.dumps(parts), "mock", 1, 1))
    return use


def test_agent_drafts_letter_when_asked(mock_parts):
    mock_parts({"opening": "Sorry.", "remedy": "refund", "letter": True,
                "letter_details": {"order_number": "SH-1", "item_ordered": "made-up item"}})
    out = run_agent(MSG)
    a, t = out["answer"], out["trace"]
    assert LETTER_HEADING in a and "SH-1" in a and "made-up item" not in a and "**What to attach**" in a
    assert t["tools_called"][-1] == {"name": "draft_complaint_letter",
                                     "args": {"categories": ["late_or_no_delivery"], "remedy": "refund"}}
    assert t["letter"]["filled"] == ["order_number"] and len(t["llm_calls"]) == 3  # no extra model call
    assert a.index(LETTER_HEADING) < a.index("*Educational")


@pytest.mark.parametrize("flag", [False, "yes", None])
def test_no_letter_unless_flag_is_true(mock_parts, flag):
    mock_parts({"opening": "Sorry.", "remedy": "refund", "letter": flag})
    out = run_agent(MSG)
    assert LETTER_HEADING not in out["answer"] and "letter" not in out["trace"]
    assert [c["name"] for c in out["trace"]["tools_called"]] == ["classify_complaint", "lookup_consumer_rights"]


def test_unstated_remedy_letter_also_asks(mock_parts):
    mock_parts({"opening": "Sorry.", "remedy": "unstated", "letter": True})
    a = run_agent("My phone has not arrived. Write a complaint letter.")["answer"]
    assert "[choose: a refund or compensation]" in a and "What would you like to ask for" in a


def test_v1_never_drafts_a_letter(mock_parts):
    mock_parts({"opening": "Sorry.", "letter": True})
    assert LETTER_HEADING not in v1.run_agent(MSG)["answer"]
