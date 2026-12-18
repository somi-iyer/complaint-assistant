"""Usage log (one JSON line per LLM call) and daily budget guards read from that log."""
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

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


def today_totals(role: str | None = None, tz: str | None = None) -> tuple[int, int]:
    """Real (not mock, not cached) calls and tokens logged today, optionally for one role.
    "Today" is the local date, or the date in time zone `tz` (Gemini's free-tier day ends at midnight Pacific)."""
    zone = ZoneInfo(tz) if tz else None
    path, calls, tokens = log_path(), 0, 0
    today = datetime.now(zone).astimezone(zone).date()
    if not path.exists():
        return 0, 0
    for line in path.read_text(encoding="utf-8").splitlines():
        rec = json.loads(line)
        if (datetime.fromisoformat(rec["timestamp"]).astimezone(zone).date() != today
                or rec["model"] == "mock" or rec.get("cached") or (role and rec.get("role") != role)):
            continue
        calls += 1
        tokens += rec["input_tokens"] + rec["output_tokens"]
    return calls, tokens


def check_budget(role: str) -> None:
    """Agent (Groq) and grader (Gemini) have separate daily budgets, as their free tiers are separate."""
    if role == "grader":
        max_grader = int(os.getenv("MAX_GRADER_CALLS_PER_DAY", "18"))
        grader_calls, _ = today_totals("grader", os.getenv("GRADER_DAY_TZ", "America/Los_Angeles"))
        if grader_calls >= max_grader:
            raise BudgetExceeded(f"Daily grader budget reached: {grader_calls}/{max_grader} calls.")
        return
    max_calls = int(os.getenv("MAX_CALLS_PER_DAY", "90"))
    max_tokens = int(os.getenv("MAX_TOKENS_PER_DAY", "180000"))
    calls, tokens = today_totals("agent")
    if calls >= max_calls or tokens >= max_tokens:
        raise BudgetExceeded(
            f"Daily agent budget reached: {calls}/{max_calls} calls, {tokens}/{max_tokens} tokens. "
            "Raise the limits in .env only if you are sure the free tier allows it."
        )
