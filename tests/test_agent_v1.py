"""Zero-token check of the v1 tool loop with the scripted mock model."""
import json

import pytest

from src.agent.v1 import run_agent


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
