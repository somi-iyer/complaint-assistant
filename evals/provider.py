"""Promptfoo Python provider: runs the agent for the stage in config and returns answer, token usage and trace."""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def call_api(prompt, options, context):
    stage = options.get("config", {}).get("stage", "v0")
    case_id = context.get("vars", {}).get("case_id")
    try:
        result = importlib.import_module(f"src.agent.{stage}").run_agent(prompt, case_id=case_id)
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    calls = result["trace"]["llm_calls"]
    prompt_t = sum(c["input_tokens"] for c in calls)
    completion_t = sum(c["output_tokens"] for c in calls)
    return {
        "output": result["answer"],
        "tokenUsage": {"total": prompt_t + completion_t, "prompt": prompt_t,
                       "completion": completion_t, "numRequests": len(calls)},
        "cached": all(c.get("cached") for c in calls),
        "metadata": {"trace": result["trace"]},
    }
