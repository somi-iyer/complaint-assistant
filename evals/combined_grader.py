"""Promptfoo python assertions: hallucination and tone from one grader call (the second assertion is a src/llm cache hit)."""
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.llm import get_provider  # noqa: E402

RUBRIC = Path(__file__).resolve().parent / "rubrics" / "hallucination_tone.txt"
ERRORS_DIR = Path(__file__).resolve().parents[1] / ".cache" / "grader_errors"
ERROR_HOLD_SECONDS = 300  # after a failed call, the other assertion must not retry at once (owner rule: wait 5 min)
LOCK_WAIT_SECONDS = 240  # Promptfoo runs both assertions at once; the second waits for the first call (timeout 180 s)


def build_messages(output: str, reference: str) -> list:
    rubric = RUBRIC.read_text(encoding="utf-8").replace("{{reference}}", reference)
    return [{"role": "user", "content": f"{rubric}\nReply to grade:\n<<<\n{output}\n>>>"}]


def parse(text: str) -> dict:
    """Grader reply -> {"hallucination": {...}, "tone": {...}}; raises ValueError if malformed."""
    match = re.search(r"\{.*\}", text, re.S)
    if not match:
        raise ValueError(f"no JSON in grader reply: {text[:200]!r}")
    data = json.loads(match.group(0))
    for dim in ("hallucination", "tone"):
        if data.get(dim, {}).get("score") not in (0, 0.5, 1):
            raise ValueError(f"bad {dim} score in grader reply: {text[:200]!r}")
    return data


def _error_marker(messages: list) -> Path:
    key = hashlib.sha256(json.dumps(messages, sort_keys=True).encode("utf-8")).hexdigest()
    return Path(os.getenv("GRADER_ERRORS_DIR", ERRORS_DIR)) / f"{key}.txt"


def _lock(path: Path) -> bool:
    """Take a lock file, waiting while another assertion holds it; a lock older than the wait is stale."""
    path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + LOCK_WAIT_SECONDS
    while True:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL))
            return True
        except FileExistsError:
            if time.time() - path.stat().st_mtime > LOCK_WAIT_SECONDS:
                path.unlink(missing_ok=True)
            elif time.time() > deadline:
                return False
            time.sleep(1)


def _grade(dim: str, output: str, context) -> dict:
    vars_ = context.get("vars", {})
    messages = build_messages(output, vars_.get("reference", ""))
    marker = _error_marker(messages)
    lock = marker.with_suffix(".lock")
    if not _lock(lock):
        return {"pass": False, "score": 0, "reason": "grader error: timed out waiting for the other assertion's call"}
    try:
        return _grade_locked(dim, messages, marker, vars_)
    finally:
        lock.unlink(missing_ok=True)


def _grade_locked(dim, messages, marker, vars_) -> dict:
    if marker.exists() and time.time() - marker.stat().st_mtime < ERROR_HOLD_SECONDS:
        return {"pass": False, "score": 0,
                "reason": f"grader error (not retried, failed under 5 min ago): {marker.read_text(encoding='utf-8')}"}
    try:
        resp = get_provider("grader").complete(messages, role="grader", stage="v2", case_id=vars_.get("case_id"))
        result = parse(resp.text)[dim]
    except Exception as e:
        err = f"{type(e).__name__}: {e}"[:300]
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(err, encoding="utf-8")
        return {"pass": False, "score": 0, "reason": f"grader error: {err}"}
    score = float(result["score"])
    return {"pass": score == 1, "score": score, "reason": result.get("reason", "")}


def hallucination(output, context):
    return _grade("hallucination", output, context)


def tone(output, context):
    return _grade("tone", output, context)
