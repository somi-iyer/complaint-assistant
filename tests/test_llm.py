"""Zero-token checks for the LLM layer and v0 agent (mock model only)."""
import json

import pytest

from src.agent.v0 import run_agent
from src.llm import BudgetExceeded, get_provider


@pytest.fixture(autouse=True)
def mock_env(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "mock")
    monkeypatch.setenv("USAGE_LOG_PATH", str(tmp_path / "usage.jsonl"))
    return tmp_path / "usage.jsonl"


def test_agent_returns_answer_and_trace(mock_env):
    out = run_agent("My parcel is late", case_id="t1")
    assert out["answer"]
    assert out["trace"]["stage"] == "v0" and out["trace"]["tools_called"] == []
    assert len(out["trace"]["llm_calls"]) == 1


def test_one_log_line_per_call(mock_env):
    run_agent("a", case_id="t1")
    run_agent("b", case_id="t2")
    lines = [json.loads(l) for l in mock_env.read_text().splitlines()]
    assert [l["case_id"] for l in lines] == ["t1", "t2"]
    assert {"timestamp", "model", "role", "stage", "input_tokens", "output_tokens", "latency_ms"} <= lines[0].keys()


def test_budget_guard_blocks(mock_env, monkeypatch):
    from datetime import datetime
    rec = {"timestamp": datetime.now().astimezone().isoformat(), "model": "groq/x",
           "input_tokens": 10, "output_tokens": 10}
    mock_env.write_text(json.dumps(rec) + "\n")
    monkeypatch.setenv("MAX_CALLS_PER_DAY", "1")
    with pytest.raises(BudgetExceeded):
        get_provider("agent").complete([{"role": "user", "content": "x"}], role="agent", stage="v0")
