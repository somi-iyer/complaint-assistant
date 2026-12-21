"""v2 agent: v1 plus remedy handling (wanted remedy first, or ask) and a template complaint letter when asked."""
from src.agent.v1 import COMPOSE_PROMPT, classify_and_look_up, compose, write_parts
from src.llm import get_provider
from src.tools import run_tool

UNSTATED = "unstated"
REMEDIES = ("refund", "replacement_exchange", "repair", "cancellation", "compensation")
LETTER_TOOL = "draft_complaint_letter"
LETTER_HEADING = "**Draft complaint letter**"

REMEDY_KEY = f"""- "remedy": the main thing the consumer says they want, one of: {", ".join(REMEDIES)}. A question about getting a remedy (for example "how much compensation can I get") counts as wanting it. Use "{UNSTATED}" if they have not said what they want; do not guess from the problem."""
LETTER_KEYS = """- "letter": true only if the consumer asks you to write or draft a complaint letter or email; otherwise false.
- "letter_details": an object with "item_ordered", "item_received", "order_number", "order_date". Copy the consumer's exact words for each; use "" for anything they did not say. Never invent a detail."""
RULES_START = '\n\nIn "opening"'
V2_PROMPT = COMPOSE_PROMPT.replace(RULES_START, f"\n{REMEDY_KEY}\n{LETTER_KEYS}{RULES_START}")


def _label(remedy):
    return remedy.replace("_", " or ")


def _question(available):
    names = [_label(r) for r in available]
    listed = ", ".join(names[:-1]) + f" or {names[-1]}" if len(names) > 1 else names[0]
    return f"**What would you like to ask for: {listed}?**"


def run_agent(user_message: str, session_id=None, case_id=None) -> dict:
    llm = get_provider("agent")
    answer, lookups, trace = classify_and_look_up(llm, user_message, "v2", case_id)
    trace["remedy"] = UNSTATED
    if lookups:
        parts = write_parts(llm, V2_PROMPT, lookups, user_message, trace, case_id)
        if parts.get("remedy") in REMEDIES:
            trace["remedy"] = parts["remedy"]
        remedy, notice, question = trace["remedy"], "", ""
        available = list(dict.fromkeys(o["remedy"] for result in lookups for o in result["options"]))
        if remedy == UNSTATED:
            question = _question(available)
        elif remedy not in available:
            notice = f"I do not have verified information on {_label(remedy)} for this problem. These are the options I can confirm."
        letter = _letter(lookups, parts, remedy, available, user_message, trace) if parts.get("letter") is True else ""
        answer, trace["dropped_text"] = compose(lookups, parts, user_message, first_remedy=remedy,
                                                notice=notice, question=question, letter=letter)
    return {"answer": answer, "trace": trace}


def _letter(lookups, parts, remedy, available, user_message, trace):
    """Call the letter tool (code, not the model) and format its result; recorded in the trace."""
    args = {"categories": [r["category"] for r in lookups], "remedy": remedy, "available": available,
            "details": parts.get("letter_details"), "source_text": user_message}
    result = run_tool(LETTER_TOOL, args)
    trace["tools_called"].append({"name": LETTER_TOOL, "args": {"categories": args["categories"], "remedy": remedy}})
    if "letter" not in result:
        return ""
    trace["letter"] = {"filled": result["filled"], "blanks": result["blanks"]}
    return (f"{LETTER_HEADING} (fill in the parts in [brackets] and check every detail before you send it)\n\n"
            f"```\n{result['letter']}\n```\n\n**What to attach**\n" + "\n".join(f"- {a}" for a in result["attach"]))
