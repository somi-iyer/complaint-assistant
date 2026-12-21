"""v2 agent: v1 plus remedy handling, a template complaint letter when asked, and session memory across turns."""
from src.agent.v1 import COMPOSE_PROMPT, classify_and_look_up, compose, write_parts
from src.llm import get_provider
from src.memory import session as memory
from src.tools import run_tool
from src.tools.letter import check_details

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


def _memory_lookups(session, trace):
    """The model lost the category this turn: code looks up the categories found earlier (recorded as tool calls)."""
    lookups = []
    for category in session["categories"]:
        result = run_tool("lookup_consumer_rights", {"category": category})
        if result.get("found"):
            trace["tools_called"].append({"name": "lookup_consumer_rights", "args": {"category": category}})
            lookups.append(result)
    if lookups:
        trace["category"] = session["categories"][0]
        trace["secondary_category"] = session["categories"][1] if len(session["categories"]) > 1 else None
        trace["from_memory"].append("category")
    return lookups


def run_agent(user_message: str, session_id=None, case_id=None) -> dict:
    llm = get_provider("agent")
    session = memory.load(session_id) if session_id else memory.load_blank()
    text = memory.conversation_text(session["messages"], user_message)
    all_text = "\n".join(session["messages"] + [user_message])  # numbers and letter details may come from any turn
    answer, lookups, trace = classify_and_look_up(llm, text, "v2", case_id)
    trace.update(remedy=UNSTATED, from_memory=[], session_id=session_id)
    if not lookups and session["categories"]:
        lookups = _memory_lookups(session, trace)
    if lookups:
        parts = write_parts(llm, V2_PROMPT, lookups, text, trace, case_id)
        if parts.get("remedy") in REMEDIES:
            trace["remedy"] = parts["remedy"]
        elif session["remedy"] != UNSTATED:
            trace["remedy"] = session["remedy"]
            trace["from_memory"].append("remedy")
        remedy, notice, question = trace["remedy"], "", ""
        available = list(dict.fromkeys(o["remedy"] for result in lookups for o in result["options"]))
        if remedy == UNSTATED:
            question = _question(available)
        elif remedy not in available:
            notice = f"I do not have verified information on {_label(remedy)} for this problem. These are the options I can confirm."
        new = parts.get("letter_details") if isinstance(parts.get("letter_details"), dict) else {}
        details = check_details({**session["details"], **{k: v for k, v in new.items() if v}}, all_text)
        wants_letter = parts.get("letter") is True or session["letter_requested"]
        letter = _letter(lookups, details, remedy, available, all_text, trace) if wants_letter else ""
        answer, trace["dropped_text"] = compose(lookups, parts, all_text, first_remedy=remedy,
                                                notice=notice, question=question, letter=letter)
        session.update(categories=[c for c in (trace["category"], trace["secondary_category"]) if c],
                       remedy=remedy, details=details, letter_requested=wants_letter)
    if session_id:
        session["messages"].append(user_message)
        memory.save(session)
    return {"answer": answer, "trace": trace}


def _letter(lookups, details, remedy, available, all_text, trace):
    """Call the letter tool (code, not the model) and format its result; recorded in the trace."""
    args = {"categories": [r["category"] for r in lookups], "remedy": remedy, "available": available,
            "details": details, "source_text": all_text}
    result = run_tool(LETTER_TOOL, args)
    trace["tools_called"].append({"name": LETTER_TOOL, "args": {"categories": args["categories"], "remedy": remedy}})
    if "letter" not in result:
        return ""
    trace["letter"] = {"filled": result["filled"], "blanks": result["blanks"]}
    return (f"{LETTER_HEADING} (fill in the parts in [brackets] and check every detail before you send it)\n\n"
            f"```\n{result['letter']}\n```\n\n**What to attach**\n" + "\n".join(f"- {a}" for a in result["attach"]))
