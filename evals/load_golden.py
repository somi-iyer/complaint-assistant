"""Promptfoo test generator: turns golden cases in data/golden/*.yaml into Promptfoo tests for one split."""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CATEGORIES = {"late_or_no_delivery", "wrong_product", "damaged_or_defective", "unclear_or_out_of_scope"}

# Completeness: words that count as mentioning each item (matched lowercase, hyphens normalised).
SYNONYMS = {
    "refund": ["refund"],
    "replacement_exchange": ["replacement", "replace", "exchange"],
    "repair": ["repair"],
    "cancellation": ["cancel"],
    "compensation": ["compensation"],
    "grievance_officer": ["grievance officer"],
    "national_consumer_helpline": ["national consumer helpline", "1915", "consumerhelpline.gov.in"],
    "consumer_commission": ["consumer commission", "e-jagriti", "ejagriti", "e-daakhil", "edaakhil", "consumer forum"],
}


def load_cases(golden_dir=None, split="dev"):
    cases = []
    for f in sorted(Path(golden_dir or ROOT / "data" / "golden").glob("*.yaml")):
        cases += yaml.safe_load(f.read_text(encoding="utf-8")) or []
    return [c for c in cases if c["split"] == split]


def to_test(case, reference):
    exp = case["expected"]
    items = exp.get("options_must_include", []) + exp.get("next_steps_must_include", [])
    return {
        "description": f"{case['id']}: {case['why']}",
        "vars": {
            "case_id": case["id"],
            "message": case["turns"][0]["user"],
            "expected_category": exp["category"],
            "expected_tools": "classify_complaint" if exp["category"] == "unclear_or_out_of_scope"
            else "classify_complaint,lookup_consumer_rights",
            "reference": reference,
            "must_include": [{"item": i.replace("_", " "), "any": SYNONYMS[i]} for i in items],
        },
    }


def kb_reference():
    """Verified rights KB as plain text: the only facts a v1+ answer may state."""
    kb = json.loads((ROOT / "data" / "rights_kb.json").read_text(encoding="utf-8"))
    lines = [f"- {e['title']} ({e['source_name']}): {e['summary']}" for e in kb["shared"] if e["verified"]]
    for name, cat in kb["categories"].items():
        lines += [f"- [{name}] {e['title']} ({e['source_name']}): {e['summary']}" for e in cat["rights"] if e["verified"]]
        lines += [f"- [{name}] remedy {o['remedy']}: {o['note']}" for o in cat["options"] if o["verified"]]
    lines.append(f"Not covered (known gaps): {', '.join(kb['known_gaps'])}. Disclaimer: {kb['disclaimer']}")
    return "\n".join(lines)


def create_tests(config=None):
    config = config or {}
    if config.get("split", "dev") == "test":
        raise ValueError("test split is locked; run it only at the end of v2")
    cases = load_cases(config.get("golden_dir"), config.get("split", "dev"))
    reference = kb_reference() if config.get("reference") == "kb" else config.get("reference", "")
    return [to_test(c, reference) for c in cases]
