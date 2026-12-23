"""v1 agent: the model classifies, looks up rights and writes the friendly parts; code inserts the legal facts word for word."""
import json
import re

from src.llm import get_provider
from src.tools import TOOL_SCHEMAS, run_tool

MAX_LLM_CALLS = 4
NO_TOOL_ERROR = "model did not call a tool"  # Groq 400 when a forced tool call is not made
WRONG_TOOL_ERROR = "does not match request.tool_choice"  # Groq 400 when the model calls a tool other than the forced one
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

COMPOSE_PROMPT = """You help consumers in India with online-shopping complaints. You get verified facts (JSON) and the consumer's message. The app prints the legal facts itself; you choose which ones apply and write the friendly parts.

Return only a JSON object with these keys:
- "opening": 1-2 calm, kind sentences showing you understood the problem.
- "entries": list of ids from "rights" and "shared" that are useful for this complaint.
- "tips": 2-4 short practical tips (what to write, what proof to keep or attach), specific to this complaint.
- "not_covered": list of short topics the consumer explicitly asked about that the facts do not answer (for example "the exact compensation amount"). Use [] if there are none.

In "opening" and "tips", never mention laws, rights, deadlines, fees, or what a seller, platform or authority must do, and never promise an outcome."""

# Always shown: the complaint path is useful for every case. Other contact entries appear only if the model picks them.
CORE_CONTACTS = {"shared-grievance-officer", "shared-national-consumer-helpline", "shared-consumer-commission"}
CONTACTS = CORE_CONTACTS | {"shared-grievance-copy-2027", "shared-seller-details", "shared-e-jagriti"}
DEFAULT_OPENING = "I'm sorry about the trouble with your order. Here is what can help."
# Words that name a remedy (same as the eval synonyms); model text may only name remedies the lookup lists.
REMEDY_WORDS = {"refund": "refund", "replacement_exchange": "replac|exchang", "repair": "repair",
                "cancellation": "cancel", "compensation": "compensat"}
LEGAL_TALK = re.compile(r"\b(laws?|rules?|legal\w*|sections?|entitled|rights? to|must(?! be \w+ing\b)|cannot refuse|can't refuse|unfair trade|commission)\b", re.I)


def _call_record(resp):
    return {"model": resp.model, "input_tokens": resp.input_tokens, "output_tokens": resp.output_tokens,
            "latency_ms": resp.latency_ms, "cached": resp.cached}


def _first_call(llm, messages, **kw):
    """Force classify_complaint. If Groq reports a different tool, ask again offering only classify_complaint;
    if it reports no tool call, ask again without forcing. Returns (response, whether a fallback was used)."""
    forced = {"type": "function", "function": {"name": FIRST_TOOL}}
    only_first = [t for t in TOOL_SCHEMAS if t["function"]["name"] == FIRST_TOOL]
    fallback = False
    try:
        try:
            resp = llm.complete(messages, tools=TOOL_SCHEMAS, tool_choice=forced, **kw)
        except Exception as e:
            if WRONG_TOOL_ERROR not in str(e):
                raise
            fallback = True
            resp = llm.complete(messages, tools=only_first, tool_choice=forced, **kw)
    except Exception as e:
        if NO_TOOL_ERROR not in str(e):
            raise
        return llm.complete(messages, tools=TOOL_SCHEMAS, **kw), True
    if not resp.tool_calls or resp.tool_calls[0]["function"]["name"] != FIRST_TOOL:
        raise RuntimeError(f"Model ignored the forced first tool call ({FIRST_TOOL}).")
    return resp, fallback


def _parse_parts(text):
    """The model's JSON parts; {} if unreadable, so the answer still gets every verified fact."""
    found = re.search(r"\{.*\}", text, re.S)
    try:
        parts = json.loads(found.group()) if found else {}
    except json.JSONDecodeError:
        return {}
    return parts if isinstance(parts, dict) else {}


def _strings(value):
    return [v.strip() for v in value if isinstance(v, str) and v.strip()] if isinstance(value, list) else []


def _is_safe(text, user_message, other_remedies=None):
    """Model-written text may not make legal claims, name a remedy the lookup does not list, or state new numbers."""
    return (not LEGAL_TALK.search(text) and not (other_remedies and other_remedies.search(text))
            and set(re.findall(r"\d+", text)) <= set(re.findall(r"\d+", user_message)))


def _look_up_other_category(result, trace):
    """Lookup results in category order; code looks up the second recorded category if the model did not."""
    results = {result["category"]: result}
    for category in filter(None, (trace["category"], trace["secondary_category"])):
        if category not in results:
            extra = run_tool("lookup_consumer_rights", {"category": category})
            if extra.get("found"):
                trace["tools_called"].append({"name": "lookup_consumer_rights", "args": {"category": category}})
                results[category] = extra
    return sorted(results.values(), key=lambda r: r["category"] != trace["category"])


def compose(lookups, parts, user_message, first_remedy=None, notice="", question="", letter=""):
    """Build the answer; returns (answer, model-written text that was dropped). The last four are used from v2."""
    facts = lookups[0]  # shared entries and disclaimer are the same in every lookup
    picked, dropped = set(_strings(parts.get("entries"))), []
    rights, options = [], []
    for result in lookups:  # every category keeps at least one right, even if the model picked none
        rights += [e for e in result["rights"] if e["id"] in picked] or result["rights"]
        options += [o for o in result["options"] if o not in options]
    options.sort(key=lambda o: o["remedy"] != first_remedy)  # stable: no change when first_remedy is None
    rights += [e for e in facts["shared"] if e["id"] in picked - CONTACTS]
    contacts = [e for e in facts["shared"] if e["id"] in CORE_CONTACTS | (picked & CONTACTS)]

    listed = {o["remedy"] for o in options}
    other = [w for r, w in REMEDY_WORDS.items() if r not in listed]
    other_remedies = re.compile("|".join(other), re.I) if other else None
    opening = parts.get("opening") if isinstance(parts.get("opening"), str) else ""
    if opening and not _is_safe(opening, user_message, other_remedies):
        dropped.append(opening)
        opening = ""
    tips = _strings(parts.get("tips"))
    dropped += [t for t in tips if not _is_safe(t, user_message, other_remedies)]
    tips = [t for t in tips if t not in dropped]

    def fact(title, text, source):
        return f"**{title}:** {text} *(Source: {source})*"

    blocks = [opening.strip() or DEFAULT_OPENING,
              "**Your rights**\n" + "\n".join("- " + fact(e["title"], e["summary"], e["source_name"]) for e in rights),
              *([notice] if notice else []),
              "**What you can ask for**\n" + "\n".join(
                  "- " + fact(o["remedy"].replace("_", " or ").capitalize(), o["note"], o["source_name"]) for o in options),
              "**Who to contact**\n" + "\n".join(
                  f"{n}. " + fact(e["title"], e["summary"], e["source_name"]) for n, e in enumerate(contacts, 1))]
    if tips:
        blocks.append("**Practical tips**\n" + "\n".join(f"- {t}" for t in tips))
    gaps = _strings(parts.get("not_covered"))
    if gaps:
        blocks.append("\n".join(f"I do not have verified information on {g.rstrip('.')}." for g in gaps))
    if letter:
        blocks.append(letter)
    if question:
        blocks.append(question)
    blocks.append(f"*{facts['disclaimer']}*")
    return "\n\n".join(blocks), dropped


def classify_and_look_up(llm, user_message, stage, case_id=None):
    """Tool loop; returns (answer or "", lookup results, trace). There is an answer only if no rights were looked up."""
    messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_message}]
    trace = {"stage": stage, "model": llm.model, "category": None, "secondary_category": None,
             "tools_called": [], "llm_calls": [], "stopped": None,
             "forced_call_fallback": False, "parts": None, "dropped_text": []}
    kw = {"role": "agent", "stage": stage, "case_id": case_id}
    answer, lookups = "", []
    for turn in range(MAX_LLM_CALLS):
        if turn == 0:
            resp, trace["forced_call_fallback"] = _first_call(llm, messages, **kw)
        else:
            resp = llm.complete(messages, tools=TOOL_SCHEMAS, **kw)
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
        if name == "lookup_consumer_rights" and result.get("found"):
            lookups, trace["stopped"] = _look_up_other_category(result, trace), "answer"
            break
        clean = {"id": call["id"], "type": "function",
                 "function": {"name": name, "arguments": call["function"].get("arguments") or "{}"}}
        messages.append({"role": "assistant", "content": resp.text or None, "tool_calls": [clean]})
        messages.append({"role": "tool", "tool_call_id": call["id"], "content": json.dumps(result)})
    else:
        trace["stopped"] = "max_llm_calls"
    return answer, lookups, trace


def write_parts(llm, prompt, lookups, user_message, trace, case_id=None):
    """One model call for the friendly parts (JSON); recorded in the trace."""
    facts = lookups[0] if len(lookups) == 1 else lookups
    content = f"Verified facts:\n{json.dumps(facts)}\n\nConsumer's message:\n{user_message}"
    resp = llm.complete([{"role": "system", "content": prompt}, {"role": "user", "content": content}],
                        role="agent", stage=trace["stage"], case_id=case_id)
    trace["llm_calls"].append(_call_record(resp))
    trace["parts"] = _parse_parts(resp.text)
    return trace["parts"]


def run_agent(user_message: str, session_id=None, case_id=None) -> dict:
    llm = get_provider("agent")
    answer, lookups, trace = classify_and_look_up(llm, user_message, "v1", case_id)
    if lookups:
        parts = write_parts(llm, COMPOSE_PROMPT, lookups, user_message, trace, case_id)
        answer, trace["dropped_text"] = compose(lookups, parts, user_message)
    return {"answer": answer, "trace": trace}
