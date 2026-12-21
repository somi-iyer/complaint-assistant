"""Zero-token checks of v2 remedy handling with the scripted mock model (always late_or_no_delivery)."""
import json

import pytest

from src.agent import v1
from src.agent.v2 import REMEDIES, REMEDY_KEY, V2_PROMPT, run_agent
from src.llm.provider import LLMResponse, MockProvider

ASKS = "What would you like to ask for: refund or compensation?"


@pytest.fixture(autouse=True)
def mock_env(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "mock")
    monkeypatch.setenv("USAGE_LOG_PATH", str(tmp_path / "usage.jsonl"))


def _run(monkeypatch, remedy):
    real = MockProvider._call
    monkeypatch.setattr(MockProvider, "_call", lambda self, m, t, tool_choice=None: real(self, m, t, tool_choice)
                        if t else LLMResponse(json.dumps({"opening": "Sorry.", "remedy": remedy}), "mock", 1, 1))
    return run_agent("My phone has not arrived.")


def test_prompt_adds_the_remedy_and_letter_keys_to_v1():
    assert REMEDY_KEY in V2_PROMPT and all(r in V2_PROMPT for r in REMEDIES)
    assert '"letter_details"' in V2_PROMPT and V2_PROMPT.index('"letter"') < V2_PROMPT.index('In "opening"')


def test_asks_when_remedy_is_unstated():
    out = run_agent("My phone has not arrived.")
    assert out["trace"]["stage"] == "v2" and out["trace"]["remedy"] == "unstated" and len(out["trace"]["llm_calls"]) == 3
    assert ASKS in out["answer"]


def test_stated_remedy_comes_first_without_asking(monkeypatch):
    out = _run(monkeypatch, "compensation")
    a = out["answer"]
    assert out["trace"]["remedy"] == "compensation" and "What would you like" not in a
    assert a.index("**Compensation:**") < a.index("**Refund:**")


def test_remedy_missing_from_kb_is_admitted(monkeypatch):
    a = _run(monkeypatch, "replacement_exchange")["answer"]
    assert "I do not have verified information on replacement or exchange for this problem." in a
    assert "**Refund:**" in a and "What would you like" not in a


@pytest.mark.parametrize("bad", ["free gift", None, ["refund"]])
def test_unknown_remedy_counts_as_unstated(monkeypatch, bad):
    out = _run(monkeypatch, bad)
    assert out["trace"]["remedy"] == "unstated" and ASKS in out["answer"]


def test_v1_does_not_handle_remedies():
    out = v1.run_agent("My phone has not arrived.")
    assert "remedy" not in out["trace"] and "What would you like" not in out["answer"]
