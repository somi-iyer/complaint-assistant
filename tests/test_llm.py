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
    rec = {"timestamp": datetime.now().astimezone().isoformat(), "model": "groq/x", "role": "agent",
           "input_tokens": 10, "output_tokens": 10}
    mock_env.write_text(json.dumps(rec) + "\n")
    monkeypatch.setenv("MAX_CALLS_PER_DAY", "1")
    with pytest.raises(BudgetExceeded):
        get_provider("agent").complete([{"role": "user", "content": "x"}], role="agent", stage="v0")


def test_grader_bridge_logs_grader_role(mock_env, monkeypatch):
    import sys
    sys.path.insert(0, "evals")
    import grader_provider
    monkeypatch.setenv("GRADER_MODEL", "mock")
    msgs = json.dumps([{"role": "system", "content": "grade"}, {"role": "user", "content": "Output: hi"}])
    out = grader_provider.call_api(msgs, {"config": {"stage": "v0"}}, {"vars": {"case_id": "t1"}})
    assert json.loads(out["output"])["pass"] is False
    line = json.loads(mock_env.read_text().splitlines()[-1])
    assert line["role"] == "grader" and line["case_id"] == "t1"


class _CountingProvider:
    """Builds a fake non-mock provider that counts real calls."""

    @staticmethod
    def make():
        from src.llm.provider import LLMProvider, LLMResponse

        class Fake(LLMProvider):
            calls = 0

            def _call(self, messages, tools):
                Fake.calls += 1
                return LLMResponse("hello", self.model, 10, 5)

        return Fake("fake/model", 0, "agent")


def test_cache_reuses_response(mock_env, tmp_path, monkeypatch):
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path / "cache"))
    p = _CountingProvider.make()
    msgs = [{"role": "user", "content": "same"}]
    first = p.complete(msgs, role="agent", stage="v0")
    second = p.complete(msgs, role="agent", stage="v0")
    assert type(p).calls == 1 and not first.cached and second.cached and second.text == "hello"
    lines = [json.loads(l) for l in mock_env.read_text().splitlines()]
    assert [l["cached"] for l in lines] == [False, True] and lines[1]["input_tokens"] == 0


def test_grader_budget_blocks(mock_env, monkeypatch):
    from datetime import datetime
    rec = {"timestamp": datetime.now().astimezone().isoformat(), "model": "gemini/x", "role": "grader",
           "input_tokens": 10, "output_tokens": 10, "cached": False}
    mock_env.write_text(json.dumps(rec) + "\n")
    monkeypatch.setenv("MAX_GRADER_CALLS_PER_DAY", "1")
    from src.llm.usage import check_budget
    check_budget("agent")
    with pytest.raises(BudgetExceeded):
        check_budget("grader")


def test_grader_calls_do_not_use_agent_budget(mock_env, monkeypatch):
    from datetime import datetime
    rec = {"timestamp": datetime.now().astimezone().isoformat(), "model": "gemini/x", "role": "grader",
           "input_tokens": 10, "output_tokens": 10, "cached": False}
    mock_env.write_text(json.dumps(rec) + "\n")
    monkeypatch.setenv("MAX_CALLS_PER_DAY", "1")
    from src.llm.usage import check_budget
    check_budget("agent")


def test_failed_call_is_logged_and_counts_toward_grader_budget(mock_env, monkeypatch):
    from src.llm.provider import LLMProvider

    class Failing(LLMProvider):
        def _call(self, messages, tools):
            raise TimeoutError("slow")

    monkeypatch.setenv("MAX_GRADER_CALLS_PER_DAY", "1")
    p = Failing("fake/model", 0, "grader")
    with pytest.raises(TimeoutError):
        p.complete([{"role": "user", "content": "x"}], role="grader", stage="v0")
    line = json.loads(mock_env.read_text().splitlines()[-1])
    assert line["error"] == "TimeoutError" and line["role"] == "grader"
    with pytest.raises(BudgetExceeded):
        p.complete([{"role": "user", "content": "y"}], role="grader", stage="v0")


def test_grader_day_follows_pacific_midnight(mock_env):
    from datetime import datetime, timedelta, timezone
    from zoneinfo import ZoneInfo
    from src.llm.usage import today_totals
    ist = timezone(timedelta(hours=5, minutes=30))
    start_pt = datetime.now(ZoneInfo("America/Los_Angeles")).replace(hour=0, minute=0, second=1, microsecond=0)
    recs = [{"timestamp": t.astimezone(ist).isoformat(), "model": "gemini/x", "role": "grader",
             "input_tokens": 1, "output_tokens": 1, "cached": False}
            for t in (start_pt, start_pt - timedelta(seconds=2))]  # just after / just before Pacific midnight
    mock_env.write_text("\n".join(json.dumps(r) for r in recs) + "\n")
    assert today_totals("grader", "America/Los_Angeles")[0] == 1
