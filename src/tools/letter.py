"""draft_complaint_letter: fills a fixed letter template (no LLM); details are kept only if the consumer wrote them."""
from .rights import _kb

DETAILS = {"item_ordered": "[item ordered]", "item_received": "[item received]",
           "order_number": "[order number]", "order_date": "[order date]"}
PROBLEMS = {
    "late_or_no_delivery": "The order has not reached me, or reached me after the promised delivery date.",
    "wrong_product": "The item I received is not the item I ordered.",
    "damaged_or_defective": "The item I received is damaged or does not work properly.",
}
REMEDY_WORDS = {"refund": "a refund", "replacement_exchange": "a replacement or exchange", "repair": "a repair",
                "cancellation": "cancellation of the order", "compensation": "compensation"}
ATTACH_ALL = ["Order confirmation or invoice showing the order number", "Proof of payment",
              "Screenshots of your messages or calls with the seller or platform, with dates"]
ATTACH = {
    "late_or_no_delivery": ["Screenshots of the promised delivery date and of the tracking page"],
    "wrong_product": ["Photos of the item you received, next to the product page of what you ordered",
                      "Photo of the package label"],
    "damaged_or_defective": ["Photos or video of the damage or fault (an unboxing video, if you have one)",
                             "Warranty card, if there is one"],
}


def check_details(details, source_text):
    """Keep a detail only if it appears word for word in what the consumer wrote; others become blanks."""
    details = details if isinstance(details, dict) else {}
    text = source_text.lower()
    kept = {}
    for key in DETAILS:
        value = details.get(key)
        if isinstance(value, str) and value.strip() and value.strip().lower() in text:
            kept[key] = value.strip()
    return kept


def draft_complaint_letter(categories, remedy, available, details=None, source_text="") -> dict:
    """Letter text, what to attach, and which details were filled from the consumer's own words."""
    cats = [c for c in categories if c in PROBLEMS]
    if not cats:
        return {"error": "no complaint category to write a letter for"}
    kept = check_details(details, source_text)
    d = {**DETAILS, **kept}
    if remedy in REMEDY_WORDS:
        wanted = REMEDY_WORDS[remedy]
    else:
        wanted = "[choose: " + " or ".join(REMEDY_WORDS[r] for r in available if r in REMEDY_WORDS) + "]"
    problems = [PROBLEMS[c] for c in cats]
    if "wrong_product" in cats:
        problems.insert(cats.index("wrong_product") + 1, f"I received {d['item_received']} instead.")
    officer = next(e for e in _kb()["shared"] if e["id"] == "shared-grievance-officer")
    letter = "\n".join([
        "To: The Grievance Officer, [platform or seller name]",
        f"Subject: Complaint about order {d['order_number']}",
        "",
        "Dear Grievance Officer,",
        "",
        f"I placed order {d['order_number']} on {d['order_date']} for the following item: {d['item_ordered']}. "
        + " ".join(problems),
        "",
        f"I request {wanted} for this order.",
        "",
        "Please acknowledge this complaint, give me a ticket number to track it, and resolve it within the "
        f"time limits in the {officer['source_name']}.",
        "",
        "Yours sincerely,",
        "[your name]",
        "[phone and email]",
    ])
    attach = ATTACH_ALL + [a for c in cats for a in ATTACH[c]]
    return {"letter": letter, "attach": attach, "filled": sorted(kept),
            "blanks": [k for k in DETAILS if k not in kept]}
