"""Load model settings for a role from config/models.yaml, with an env override (e.g. AGENT_MODEL=mock)."""
import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def model_settings(role: str) -> dict:
    with open(ROOT / "config" / "models.yaml", encoding="utf-8") as f:
        settings = dict(yaml.safe_load(f)[role])
    override = os.getenv(f"{role.upper()}_MODEL")
    if override:
        settings["model"] = override
    return settings
