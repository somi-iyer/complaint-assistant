"""Zero-token checks of session memory, the CLI chat and multi-turn eval runs (mock model, always late_or_no_delivery)."""
import json

import pytest

from evals import provider
from src import cli
from src.agent import v2
from src.agent.v2 import LETTER_HEADING, run_agent
from src.llm.provider import LLMResponse, MockProvider
from src.memory import session as memory

ASKS = "What would you like to ask for"


@pytest.fixture(autouse=True)
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("AGENT_MODEL", "mock")
    monkeypatch.setenv("USAGE_LOG_PATH", str(tmp_path / "usage.jsonl"))
    monkeypatch.setenv("SESSIONS_DIR", str(tmp_path / "sessions"))


@pytest.fixture
def replies(monkeypatch):
    """Script the friendly-parts reply for each turn in order; records the user text the model saw."""
    seen = []
    real = MockProvider._call

    def script(*parts_per_turn):
        queue = list(parts_per_turn)

        def call(self, m, t, tool_choice=None):
            if t:
                return real(self, m, t, tool_choice)
            seen.append(m[1]["content"])
            return LLMResponse(json.dumps(queue.pop(0)), "mock", 1, 1)
        monkeypatch.setattr(MockProvider, "_call", call)
        return seen
    return script


def test_session_file_round_trip_and_bad_ids():
    s = memory.load("abc-1")
    assert s["messages"] == [] and s["remedy"] == "unstated"
    s["messages"].append("hi")
    memory.save(s)
    assert memory.load("abc-1")["messages"] == ["hi"]
    for bad in ["../x", "a b", "", None]:
        with pytest.raises(ValueError):
            memory.load(bad)


def test_conversation_text_is_unchanged_for_one_turn():
    assert memory.conversation_text([], "My phone is late.") == "My phone is late."  # keeps the single-turn cache
    text = memory.conversation_text(["My order has a problem."], "It is late.")
    assert text.index("My order has a problem.") < text.index("Latest message:\nIt is late.")


def test_second_turn_sees_earlier_messages_and_remembers_remedy(replies):
    seen = replies({"remedy": "refund"}, {"remedy": "unstated"})
    run_agent("My phone has not arrived.", session_id="s1")
    out = run_agent("Any update?", session_id="s1")
    assert "My phone has not arrived." in seen[1] and "Latest message:\nAny update?" in seen[1]
    assert out["trace"]["remedy"] == "refund" and out["trace"]["from_memory"] == ["remedy"]
    assert ASKS not in out["answer"]
    assert memory.load("s1")["messages"] == ["My phone has not arrived.", "Any update?"]


def test_category_from_memory_when_the_model_loses_it(replies, monkeypatch):
    replies({"remedy": "unstated"}, {"remedy": "unstated"})
    run_agent("My phone has not arrived.", session_id="s2")
    real = v2.classify_and_look_up

    def unclear(llm, text, stage, case_id=None):
        answer, _, trace = real(llm, text, stage, case_id)
        trace.update(category="unclear_or_out_of_scope", tools_called=trace["tools_called"][:1])
        return "What went wrong?", [], trace
    monkeypatch.setattr(v2, "classify_and_look_up", unclear)
    out = run_agent("Thanks.", session_id="s2")
    t = out["trace"]
    assert t["category"] == "late_or_no_delivery" and "category" in t["from_memory"]
    assert t["tools_called"][-1] == {"name": "lookup_consumer_rights", "args": {"category": "late_or_no_delivery"}}
    assert "What went wrong?" not in out["answer"] and "**Your rights**" in out["answer"]


def test_letter_request_and_details_carry_over(replies):
    replies({"remedy": "refund", "letter": True, "letter_details": {"order_number": "AB-12", "item_ordered": "a lamp"}},
            {"remedy": "refund", "letter": False, "letter_details": {"order_date": "5 May"}})
    run_agent("My lamp order AB-12 has not arrived.", session_id="s3")
    out = run_agent("I ordered it on 5 May.", session_id="s3")
    a = out["answer"]
    assert LETTER_HEADING in a and "AB-12" in a and "5 May" in a and "a lamp" not in a  # "a lamp" was not written
    assert memory.load("s3")["details"] == {"order_number": "AB-12", "order_date": "5 May"}


def test_no_session_id_saves_nothing(replies, tmp_path):
    replies({"remedy": "refund"})
    run_agent("My phone has not arrived.")
    assert not (tmp_path / "sessions").exists()


def test_cli_chat_keeps_one_session(replies):
    replies({"remedy": "unstated"}, {"remedy": "refund"})
    inputs, printed = iter(["My phone has not arrived.", "", "A refund please.", "quit"]), []
    cli.main([], input_fn=lambda _: next(inputs), print_fn=printed.append)
    sid = printed[0].split()[1].rstrip(".")
    assert len(memory.load(sid)["messages"]) == 2 and ASKS in printed[1] and ASKS not in printed[2]
    assert printed[-1].endswith(f"--session {sid}")


def test_cli_reports_errors_and_continues(monkeypatch):
    monkeypatch.setattr(cli, "run_agent", lambda m, session_id: (_ for _ in ()).throw(RuntimeError("budget")))
    inputs, printed = iter(["hello", "quit"]), []
    cli.main(["--session", "s4"], input_fn=lambda _: next(inputs), print_fn=printed.append)
    assert "[error] RuntimeError: budget" in printed[1] and printed[0].startswith("Session s4.")


def test_eval_provider_runs_every_turn_in_a_temporary_session(replies, tmp_path):
    replies({"remedy": "unstated"}, {"remedy": "refund"})
    out = provider.call_api("My phone has not arrived.", {"config": {"stage": "v2"}},
                            {"vars": {"case_id": "m", "turns": json.dumps(["My phone has not arrived.", "Refund."])}})
    turns = out["metadata"]["turns"]
    assert [t["asks_remedy"] for t in turns] == [True, False] and turns[1]["remedy"] == "refund"
    assert out["tokenUsage"]["numRequests"] == 6 and not (tmp_path / "sessions").exists()
