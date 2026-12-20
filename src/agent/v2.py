"""v2 agent: v1 plus remedy handling (puts the wanted remedy first, or asks when it is not stated)."""
from src.agent.v1 import COMPOSE_PROMPT, classify_and_look_up, compose, write_parts
from src.llm import get_provider

UNSTATED = "unstated"
REMEDIES = ("refund", "replacement_exchange", "repair", "cancellation", "compensation")

REMEDY_KEY = f"""- "remedy": the main thing the consumer says they want, one of: {", ".join(REMEDIES)}. Use "{UNSTATED}" if they have not said what they want; do not guess from the problem."""
RULES_START = '\n\nIn "opening"'
V2_PROMPT = COMPOSE_PROMPT.replace(RULES_START, f"\n{REMEDY_KEY}{RULES_START}")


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
        answer, trace["dropped_text"] = compose(lookups, parts, user_message, first_remedy=remedy,
                                                notice=notice, question=question)
    return {"answer": answer, "trace": trace}
