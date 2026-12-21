"""Promptfoo Python provider: runs the agent for the stage in config (all turns of a multi-turn case) and returns
the final answer, token usage and trace."""
import importlib
import json
import os
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ASKS_REMEDY = "What would you like to ask for"


def _run_turns(agent, turns, case_id):
    """Every turn in one fresh session, kept in a temporary folder; returns the last result and one record per turn."""
    old = os.environ.get("SESSIONS_DIR")
    records, calls = [], []
    with tempfile.TemporaryDirectory() as folder:
        os.environ["SESSIONS_DIR"] = folder
        try:
            for n, message in enumerate(turns):
                if n:  # Groq free tier: 8k tokens a minute; a 3-turn case needs ~15k
                    time.sleep(float(os.environ.get("TURN_PAUSE_SECONDS") or 0))
                result = agent.run_agent(message, session_id="eval", case_id=case_id)
                t = result["trace"]
                calls += t["llm_calls"]
                records.append({"category": t["category"], "secondary_category": t["secondary_category"],
                                "remedy": t.get("remedy"), "asks_remedy": ASKS_REMEDY in result["answer"],
                                "from_memory": t.get("from_memory", []), "answer_chars": len(result["answer"])})
        finally:
            if old is None:
                os.environ.pop("SESSIONS_DIR", None)
            else:
                os.environ["SESSIONS_DIR"] = old
    return result, records, calls


def call_api(prompt, options, context):
    stage = options.get("config", {}).get("stage", "v0")
    vars_ = context.get("vars", {})
    case_id = vars_.get("case_id")
    turns = json.loads(vars_["turns"]) if vars_.get("turns") else [prompt]
    agent = importlib.import_module(f"src.agent.{stage}")
    try:
        if len(turns) > 1:
            result, records, calls = _run_turns(agent, turns, case_id)
        else:
            result, records = agent.run_agent(prompt, case_id=case_id), None
            calls = result["trace"]["llm_calls"]
    except Exception as e:
        return {"error": f"{type(e).__name__}: {e}"}
    prompt_t = sum(c["input_tokens"] for c in calls)
    completion_t = sum(c["output_tokens"] for c in calls)
    metadata = {"trace": result["trace"]}
    if records:
        metadata["turns"] = records
    return {
        "output": result["answer"],
        "tokenUsage": {"total": prompt_t + completion_t, "prompt": prompt_t,
                       "completion": completion_t, "numRequests": len(calls)},
        "cached": all(c.get("cached") for c in calls),
        "metadata": metadata,
    }
