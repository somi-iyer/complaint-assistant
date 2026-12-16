"""classify_complaint: checks and records the category the agent chose (no LLM call)."""
CATEGORIES = ("late_or_no_delivery", "wrong_product", "damaged_or_defective", "unclear_or_out_of_scope")
FALLBACK = "unclear_or_out_of_scope"


def classify_complaint(category: str, secondary_category: str | None = None) -> dict:
    category = (category or "").strip()
    secondary = (secondary_category or "").strip() or None
    errors = []
    if category not in CATEGORIES:
        errors.append(f"unknown category '{category}'")
    if secondary is not None and (secondary not in CATEGORIES or secondary in (FALLBACK, category)):
        errors.append(f"invalid secondary_category '{secondary}'")
    if category == FALLBACK and secondary is not None:
        errors.append("unclear_or_out_of_scope cannot have a secondary category")
    if errors:
        return {"valid": False, "error": "; ".join(errors), "allowed_categories": list(CATEGORIES)}
    return {"valid": True, "category": category, "secondary_category": secondary}
