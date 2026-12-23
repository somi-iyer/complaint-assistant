"""Zero-token check of the v1 tool loop with the scripted mock model."""
import json

import pytest

from src.agent.v1 import DEFAULT_OPENING, run_agent
from src.llm.provider import LLMResponse, MockProvider
from src.tools import lookup_consumer_rights


@pytest.fixture(autouse=True)
def mock_env(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "mock")
    monkeypatch.setenv("USAGE_LOG_PATH", str(tmp_path / "usage.jsonl"))
    return tmp_path / "usage.jsonl"


def test_v1_loop_calls_tools_in_order_and_traces(mock_env):
    out = run_agent("My phone has not arrived after 10 days.", case_id="t1")
    t = out["trace"]
    assert out["answer"].startswith("[mock]")
    assert [c["name"] for c in t["tools_called"]] == ["classify_complaint", "lookup_consumer_rights"]
    assert t["tools_called"][0]["args"] == {"category": "late_or_no_delivery"}
    assert t["category"] == "late_or_no_delivery" and t["stage"] == "v1" and t["stopped"] == "answer"
    assert len(t["llm_calls"]) == 3
    lines = [json.loads(line) for line in mock_env.read_text().splitlines()]
    assert len(lines) == 3 and all(r["stage"] == "v1" and r["model"] == "mock" for r in lines)


def test_v1_forces_classify_on_first_call_only(monkeypatch):
    seen, real = [], MockProvider._call

    def spy(self, messages, tools, tool_choice=None):
        seen.append(tool_choice)
        return real(self, messages, tools, tool_choice)

    monkeypatch.setattr(MockProvider, "_call", spy)
    run_agent("My phone has not arrived after 10 days.")
    assert seen == [{"type": "function", "function": {"name": "classify_complaint"}}, None, None]


def test_v1_errors_if_forced_call_is_ignored(monkeypatch):
    monkeypatch.setattr(MockProvider, "_call", lambda self, m, t, tool_choice=None: LLMResponse("hi", "mock", 1, 1))
    with pytest.raises(RuntimeError, match="forced first tool call"):
        run_agent("My phone has not arrived after 10 days.")


def _fail_when_forced(message, then):
    def call(self, messages, tools, tool_choice=None):
        if tool_choice:
            raise ValueError(message)
        return then(self, messages, tools)
    return call


def test_v1_falls_back_when_groq_reports_no_tool_call(monkeypatch):
    msg = "GroqException - Tool choice is required, but model did not call a tool"
    monkeypatch.setattr(MockProvider, "_call", _fail_when_forced(msg, MockProvider._call))
    t = run_agent("My phone has not arrived after 10 days.")["trace"]
    assert t["forced_call_fallback"] and t["category"] == "late_or_no_delivery"


def test_v1_retries_with_only_classify_when_model_calls_another_tool(monkeypatch):
    offered, real = [], MockProvider._call

    def call(self, messages, tools, tool_choice=None):
        if tool_choice:
            offered.append([t["function"]["name"] for t in tools])
            if len(tools) > 1:
                raise ValueError("attempted to call tool 'lookup_consumer_rights' which does not match "
                                 "request.tool_choice: 'classify_complaint'")
        return real(self, messages, tools, tool_choice)

    monkeypatch.setattr(MockProvider, "_call", call)
    t = run_agent("My phone has not arrived after 10 days.")["trace"]
    assert offered == [["classify_complaint", "lookup_consumer_rights"], ["classify_complaint"]]
    assert t["forced_call_fallback"] and [c["name"] for c in t["tools_called"]] == ["classify_complaint", "lookup_consumer_rights"]


def test_v1_other_errors_are_not_swallowed(monkeypatch):
    monkeypatch.setattr(MockProvider, "_call", _fail_when_forced("rate limit", MockProvider._call))
    with pytest.raises(ValueError, match="rate limit"):
        run_agent("My phone has not arrived after 10 days.")


def test_v1_answers_directly_without_lookup(monkeypatch):
    hi = _fail_when_forced("model did not call a tool", lambda s, m, t: LLMResponse("What went wrong?", "mock", 1, 1))
    monkeypatch.setattr(MockProvider, "_call", hi)
    out = run_agent("Help")
    assert out["answer"] == "What went wrong?" and len(out["trace"]["llm_calls"]) == 1 and out["trace"]["parts"] is None


def _answer_with(monkeypatch, parts, message="My phone has not arrived after 10 days."):
    real = MockProvider._call
    text = parts if isinstance(parts, str) else json.dumps(parts)
    monkeypatch.setattr(MockProvider, "_call", lambda self, m, t, tool_choice=None:
                        real(self, m, t, tool_choice) if t else LLMResponse(text, "mock", 1, 1))
    return run_agent(message)


def test_v1_prints_picked_facts_word_for_word(monkeypatch):
    out = _answer_with(monkeypatch, {"opening": "Sorry about the 10 day wait, that must be frustrating.", "entries": ["late-take-back-refund", "made-up"],
                                     "tips": ["Attach the order receipt."], "not_covered": ["the exact compensation amount"]})
    kb = lookup_consumer_rights("late_or_no_delivery")
    a = out["answer"]
    assert a.startswith("Sorry about the 10 day wait, that must be frustrating.") and "Attach the order receipt." in a and "made-up" not in a
    assert kb["rights"][0]["summary"] in a and kb["rights"][0]["source_name"] in a
    assert kb["rights"][1]["summary"] not in a  # not picked
    assert all(o["note"] in a for o in kb["options"])
    assert "I do not have verified information on the exact compensation amount." in a and a.endswith(f"*{kb['disclaimer']}*")


def test_v1_drops_model_text_naming_a_remedy_the_lookup_does_not_list(monkeypatch):
    # late_or_no_delivery lists refund and compensation only
    tips = ["Ask for a refund or replacement.", "Request an exchange.", "Ask them to repair it.",
            "Ask for a refund.", "Keep screenshots."]
    out = _answer_with(monkeypatch, {"opening": "Sorry, you can cancel and reorder.", "tips": tips})
    a = out["answer"]
    assert a.startswith(DEFAULT_OPENING) and "Ask for a refund." in a and "Keep screenshots." in a
    assert "replacement" not in a.lower() and "exchange" not in a.lower() and "repair it" not in a
    assert len(out["trace"]["dropped_text"]) == 4


def test_v1_drops_model_text_with_legal_claims_or_new_numbers(monkeypatch):
    bad = ["The seller must pay you.", "Expect a reply in 7 days.", "Ask for a copy as per the latest rules."]
    out = _answer_with(monkeypatch, {"opening": "You are entitled to a replacement.", "tips": bad + ["Keep screenshots."]})
    assert out["answer"].startswith(DEFAULT_OPENING) and "Keep screenshots." in out["answer"]
    assert not any(b in out["answer"] for b in bad) and len(out["trace"]["dropped_text"]) == 4


def test_v1_unreadable_parts_still_give_all_facts(monkeypatch):
    out = _answer_with(monkeypatch, "not json")
    assert all(r["summary"] in out["answer"] for r in lookup_consumer_rights("late_or_no_delivery")["rights"])


def test_v1_shows_rights_for_both_categories(monkeypatch):
    real = MockProvider._call

    def two_problems(self, messages, tools, tool_choice=None):
        resp = real(self, messages, tools, tool_choice)
        if tool_choice:
            resp.tool_calls[0]["function"]["arguments"] = json.dumps(
                {"category": "damaged_or_defective", "secondary_category": "late_or_no_delivery"})
        return resp  # the mock model looks up late_or_no_delivery only

    monkeypatch.setattr(MockProvider, "_call", two_problems)
    out = run_agent("My laptop came late and broken.")
    lookups = [c["args"]["category"] for c in out["trace"]["tools_called"] if c["name"] == "lookup_consumer_rights"]
    assert sorted(lookups) == ["damaged_or_defective", "late_or_no_delivery"] and len(out["trace"]["llm_calls"]) == 3
    a = out["answer"]
    defect, late = (lookup_consumer_rights(c) for c in ("damaged_or_defective", "late_or_no_delivery"))
    assert a.index(defect["rights"][0]["summary"]) < a.index(late["rights"][0]["summary"])  # main category first
    assert a.count("**Compensation:**") == 1 and a.count("**Refund:**") == 2
