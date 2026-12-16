"""v1 tools: schemas for the LLM (OpenAI/LiteLLM format) and run_tool(name, args) dispatcher."""
from .classify import CATEGORIES, classify_complaint
from .rights import lookup_consumer_rights

TOOLS = {"classify_complaint": classify_complaint, "lookup_consumer_rights": lookup_consumer_rights}

TOOL_SCHEMAS = [
    {"type": "function", "function": {
        "name": "classify_complaint",
        "description": "Record the complaint category you chose. Call this first, once. Use "
                       "unclear_or_out_of_scope if the problem is vague or not an online-shopping complaint.",
        "parameters": {"type": "object", "properties": {
            "category": {"type": "string", "enum": list(CATEGORIES)},
            "secondary_category": {"type": "string", "enum": list(CATEGORIES[:3]),
                                   "description": "Optional second problem, different from category."},
        }, "required": ["category"]},
    }},
    {"type": "function", "function": {
        "name": "lookup_consumer_rights",
        "description": "Get the verified consumer rights, remedy options and shared escalation info for one "
                       "category. Only cite what this returns.",
        "parameters": {"type": "object", "properties": {
            "category": {"type": "string", "enum": list(CATEGORIES[:3])},
        }, "required": ["category"]},
    }},
]


def run_tool(name: str, args: dict) -> dict:
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"unknown tool '{name}'", "available": list(TOOLS)}
    try:
        return fn(**(args or {}))
    except TypeError as e:
        return {"error": f"bad arguments for {name}: {e}"}
