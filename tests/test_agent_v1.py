"""Zero-token check of the v1 tool loop with the scripted mock model."""
import json

import pytest

from src.agent.v1 import run_agent
from src.llm.provider import LLMResponse, MockProvider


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
