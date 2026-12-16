"""Promptfoo grading provider: sends llm-rubric grading prompts through src/llm (role=grader) so they are logged and budget-checked."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.llm import get_provider  # noqa: E402


def _to_messages(prompt: str) -> list:
    try:
        msgs = json.loads(prompt)
        if isinstance(msgs, list) and all(isinstance(m, dict) and "role" in m for m in msgs):
            return msgs
    except (json.JSONDecodeError, TypeError):
        pass
    return [{"role": "user", "content": prompt}]


def call_api(prompt, options, context):
    stage = options.get("config", {}).get("stage", "v0")
    case_id = (context or {}).get("vars", {}).get("case_id")
    try:
        resp = get_provider("grader").complete(_to_messages(prompt), role="grader", stage=stage, case_id=case_id)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    return {
        "output": resp.text,
        "tokenUsage": {"total": resp.input_tokens + resp.output_tokens, "prompt": resp.input_tokens,
                       "completion": resp.output_tokens, "numRequests": 1},
    }
