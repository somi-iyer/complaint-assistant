"""v1 agent: tool-calling loop (classify_complaint, then lookup_consumer_rights); answers only from the rights KB."""
import json

from src.llm import get_provider
from src.tools import TOOL_SCHEMAS, run_tool

MAX_LLM_CALLS = 4
FIRST_TOOL = "classify_complaint"  # forced on the first call; the prompt alone did not guarantee it

SYSTEM_PROMPT = """You help consumers in India with complaints about online shopping.

Steps:
1. Always start by calling classify_complaint once, even if the message is vague or not about online shopping. Pick the best category: late_or_no_delivery, wrong_product, damaged_or_defective, or unclear_or_out_of_scope (vague, or not an online-shopping complaint). Add secondary_category only if a second problem is clearly stated.
2. If the category is not unclear_or_out_of_scope, call lookup_consumer_rights with that category.
3. Answer the user in plain, calm language.

Rules:
- State rights, remedies, time limits and contacts ONLY if they appear in the lookup result. Name the source (rule or section) given there.
- Keep every condition, exception and start date the lookup result gives (for example force majeure, when a fee is allowed, or "from 1 January 2027"). Never drop one to make a right sound stronger.
- Each condition, exception and source belongs only to the lookup entry it comes from. Never attach one to a different right, remedy or fee.
- If the lookup result lists replacement or repair as an option, say the consumer can ask the seller for it, and that only a Consumer Commission can order it. Never say the seller must replace or repair, or cannot refuse to. Never mention a remedy the lookup result does not list as an option.
- If the user asks something the lookup result does not cover (for example compensation amounts, fees or exact refund days), use this exact sentence: "I do not have verified information on <topic>." Do not guess a number.
- For unclear_or_out_of_scope: do not give legal information; ask what went wrong with the order, or say this assistant only covers online-shopping complaints in India.
- Keep the answer short and practical. End with the disclaimer from the lookup result, or "Educational information, not legal advice." if there was no lookup."""


def _call_record(resp):
    return {"model": resp.model, "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_ms": resp.latency_ms, "cached": resp.cached}


def run_agent(user_message: str, session_id=None, case_id=None) -> dict:
    llm = get_provider("agent")
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_message}]
    trace = {"stage": "v1", "model": llm.model, "category": None, "secondary_category": None,
             "tools_called": [], "llm_calls": [], "stopped": None}
    answer = ""
    for turn in range(MAX_LLM_CALLS):
        forced = {"type": "function", "function": {"name": FIRST_TOOL}} if turn == 0 else None
        resp = llm.complete(messages, tools=TOOL_SCHEMAS, role="agent", stage="v1", case_id=case_id,
                            tool_choice=forced)
        if forced and (not resp.tool_calls or resp.tool_calls[0]["function"]["name"] != FIRST_TOOL):
            raise RuntimeError(f"Model ignored the forced first tool call ({FIRST_TOOL}).")
        trace["llm_calls"].append(_call_record(resp))
        if not resp.tool_calls:
            answer, trace["stopped"] = resp.text, "answer"
            break
        call = resp.tool_calls[0]  # Groq gpt-oss: no parallel tool calls; handle one per turn
        name = call["function"]["name"]
        try:
            args = json.loads(call["function"].get("arguments") or "{}")
        except json.JSONDecodeError:
            args = {}
        result = run_tool(name, args)
        trace["tools_called"].append({"name": name, "args": args})
        if name == "classify_complaint" and result.get("valid"):
            trace["category"], trace["secondary_category"] = result["category"], result["secondary_category"]
        clean = {"id": call["id"], "type": "function",
                 "function": {"name": name, "arguments": call["function"].get("arguments") or "{}"}}
        messages.append({"role": "assistant", "content": resp.text or None, "tool_calls": [clean]})
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
    else:
        trace["stopped"] = "max_llm_calls"
    return {"answer": answer, "trace": trace}
