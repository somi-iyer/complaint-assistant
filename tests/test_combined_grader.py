"""Zero-token checks for the combined hallucination + tone grader."""
import pytest

from evals.combined_grader import build_messages, hallucination, parse, tone


def test_parse_accepts_fenced_json_and_rejects_bad_scores():
    text = '```json\n{"hallucination": {"score": 0.5, "reason": "x"}, "tone": {"score": 1, "reason": ""}}\n```'
    assert parse(text)["hallucination"]["score"] == 0.5
    with pytest.raises(ValueError):
        parse('{"hallucination": {"score": 2}, "tone": {"score": 1}}')
    with pytest.raises(ValueError):
        parse("no json here")


def test_both_assertions_send_the_same_prompt():
    msgs = build_messages("ANSWER", "REF FACTS")
    assert "REF FACTS" in msgs[0]["content"] and "ANSWER" in msgs[0]["content"]
    assert "{{reference}}" not in msgs[0]["content"]


def test_mock_grader_reply_fails_closed(monkeypatch, tmp_path):
    monkeypatch.setenv("GRADER_MODEL", "mock")
    monkeypatch.setenv("GRADER_ERRORS_DIR", str(tmp_path))
    ctx = {"vars": {"reference": "r", "case_id": "x"}}
    for fn in (hallucination, tone):
        r = fn("answer", ctx)
        assert r["pass"] is False and "grader error" in r["reason"]


def test_failed_call_is_not_retried_by_the_other_assertion(monkeypatch, tmp_path):
    import evals.combined_grader as cg
    monkeypatch.setenv("GRADER_ERRORS_DIR", str(tmp_path))
    calls = []

    class Boom:
        def complete(self, *a, **k):
            calls.append(1)
            raise TimeoutError("503")
    monkeypatch.setattr(cg, "get_provider", lambda role: Boom())
    ctx = {"vars": {"reference": "r", "case_id": "x"}}
    assert "grader error" in cg.hallucination("answer", ctx)["reason"]
    assert "not retried" in cg.tone("answer", ctx)["reason"]
    assert len(calls) == 1


def test_concurrent_assertions_make_one_call(monkeypatch, tmp_path):
    import threading
    import evals.combined_grader as cg
    monkeypatch.setenv("GRADER_ERRORS_DIR", str(tmp_path))
    calls, cache = [], {}

    class Slow:
        def complete(self, messages, **k):
            key = str(messages)
            if key not in cache:
                calls.append(1)
                import time; time.sleep(0.5)
                cache[key] = '{"hallucination": {"score": 1, "reason": ""}, "tone": {"score": 0.5, "reason": "a"}}'
            return type("R", (), {"text": cache[key]})()
    monkeypatch.setattr(cg, "get_provider", lambda role: Slow())
    ctx = {"vars": {"reference": "r", "case_id": "x"}}
    out = {}
    ts = [threading.Thread(target=lambda f=f: out.update({f.__name__: f("answer", ctx)})) for f in (cg.hallucination, cg.tone)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert len(calls) == 1
    assert out["hallucination"]["score"] == 1 and out["tone"]["score"] == 0.5
