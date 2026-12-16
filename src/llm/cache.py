"""Disk cache for real LLM responses, keyed on model, settings, messages and tools (LLM_CACHE=0 disables)."""
import hashlib
import json
import os
from pathlib import Path

from .config import ROOT


def enabled() -> bool:
    return os.getenv("LLM_CACHE", "1") != "0"


def _dir() -> Path:
    return Path(os.getenv("LLM_CACHE_DIR", ROOT / ".cache" / "llm"))


def make_key(model, params, messages, tools) -> str:
    blob = json.dumps({"model": model, "params": params, "messages": messages, "tools": tools},
                      sort_keys=True, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def get(key: str):
    path = _dir() / f"{key}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def put(key: str, data: dict) -> None:
    _dir().mkdir(parents=True, exist_ok=True)
    (_dir() / f"{key}.json").write_text(json.dumps(data), encoding="utf-8")
