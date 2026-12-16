"""Usage log (one JSON line per LLM call) and daily budget guard read from that log."""
import json
import os
from datetime import datetime
from pathlib import Path

from .config import ROOT


class BudgetExceeded(RuntimeError):
    pass


def log_path() -> Path:
    return Path(os.getenv("USAGE_LOG_PATH", ROOT / "logs" / "usage.jsonl"))


def log_call(record: dict) -> None:
    path = log_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {"timestamp": datetime.now().astimezone().isoformat(timespec="seconds"), **record}
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def today_totals() -> tuple[int, int]:
    """Calls and tokens logged today, ignoring mock calls."""
    path, today, calls, tokens = log_path(), datetime.now().astimezone().date().isoformat(), 0, 0
    if not path.exists():
        return 0, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if rec["timestamp"].startswith(today) and rec["model"] != "mock":
            calls += 1
            tokens += rec["input_tokens"] + rec["output_tokens"]
    return calls, tokens


def check_budget() -> None:
    max_calls = int(os.getenv("MAX_CALLS_PER_DAY", "300"))
    max_tokens = int(os.getenv("MAX_TOKENS_PER_DAY", "300000"))
    calls, tokens = today_totals()
    if calls >= max_calls or tokens >= max_tokens:
        raise BudgetExceeded(
            f"Daily budget reached: {calls}/{max_calls} calls, {tokens}/{max_tokens} tokens. "
            "Raise the limits in .env only if you are sure the free tier allows it."
        )
