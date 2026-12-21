"""Session memory: one JSON file per session with the consumer's messages, categories, remedy and letter details."""
import json
import os
import re
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UNSTATED = "unstated"


def _path(session_id):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session_id or ""):
        raise ValueError(f"invalid session id: {session_id!r}")
    return Path(os.environ.get("SESSIONS_DIR") or ROOT / "data" / "sessions") / f"{session_id}.json"


def new_session_id() -> str:
    return uuid.uuid4().hex[:8]


def load_blank(session_id=None) -> dict:
    return {"session_id": session_id, "messages": [], "categories": [], "remedy": UNSTATED,
            "details": {}, "letter_requested": False}


def load(session_id) -> dict:
    path = _path(session_id)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else load_blank(session_id)


def save(session) -> None:
    path = _path(session["session_id"])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(session, indent=2, ensure_ascii=False), encoding="utf-8")


def conversation_text(history, latest) -> str:
    """What the model sees: the latest message alone, or the earlier messages followed by it."""
    if not history:
        return latest
    earlier = "\n".join(f"- {m}" for m in history)
    return f"Earlier messages from the consumer:\n{earlier}\n\nLatest message:\n{latest}"
