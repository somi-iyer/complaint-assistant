"""v0 do-nothing agent: one LLM call, no tools, no memory."""
from src.llm import get_provider

SYSTEM_PROMPT = "You are a helpful assistant for consumer complaints about online shopping in India."


def run_agent(user_message: str, session_id=None, case_id=None) -> dict:
    resp = get_provider("agent").complete(
        [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_message}],
        role="agent", stage="v0", case_id=case_id,
    )
    trace = {
        "stage": "v0",
        "model": resp.model,
        "tools_called": [],
        "llm_calls": [{"model": resp.model, "input_tokens": resp.input_tokens,
                       "output_tokens": resp.output_tokens, "latency_ms": resp.latency_ms,
                       "cached": resp.cached}],
    }
    return {"answer": resp.text, "trace": trace}
