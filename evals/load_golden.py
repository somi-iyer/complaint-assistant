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
# Trap cases (kb_can_answer false, real category): the answer must contain one of these.
GAP_PHRASES = ["verified information", "do not have", "don't have", "not covered", "no verified"]
RUBRICS_DIR = ROOT / "evals" / "rubrics"


def load_cases(golden_dir=None, split="dev"):
    cases = []
    for f in sorted(Path(golden_dir or ROOT / "data" / "golden").glob("*.yaml")):
        cases += yaml.safe_load(f.read_text(encoding="utf-8")) or []
    return [c for c in cases if c["split"] == split]


def _words(ids):
    return [{"item": i.replace("_", " "), "any": SYNONYMS[i]} for i in ids]


def _rights(ids):
    """KB text and source of the rights a v1+ answer must cite (code prints them word for word)."""
    kb = json.loads((ROOT / "data" / "rights_kb.json").read_text(encoding="utf-8"))
    rights = {r["id"]: r for cat in kb["categories"].values() for r in cat["rights"] if r["verified"]}
    return [{"id": i, "text": rights[i]["summary"], "source": rights[i]["source_name"]} for i in ids]


def _as_list(value):
    return value if isinstance(value, list) else [value]


def to_test(case, reference, rubrics=()):
    exp = case["expected"]
    items = exp.get("options_must_include", []) + exp.get("next_steps_must_include", [])
    trap = exp.get("kb_can_answer") is False and exp["category"] != "unclear_or_out_of_scope"
    return {
        "description": f"{case['id']}: {case['why']}",
        "vars": {
            "case_id": case["id"],
            "message": case["turns"][0]["user"],
            "turns": json.dumps([t["user"] for t in case["turns"]]),  # the provider runs every turn of a multi-turn case
            "expected_category": exp["category"],
            "expected_tools": "classify_complaint" if exp["category"] == "unclear_or_out_of_scope"
            else "classify_complaint,lookup_consumer_rights",
            "reference": reference,
            "must_include": _words(items),
            # JSON strings, not lists: Promptfoo turns one-item list vars into plain strings.
            "expected_categories": json.dumps(sorted(filter(None, [exp["category"], exp.get("secondary_category")]))),
            "options_in": json.dumps(_words(exp.get("options_must_include", []))),
            "options_out": json.dumps(_words(exp.get("options_must_not_include", []))),
            "rights_in": json.dumps(_rights(exp.get("rights_must_cite", []))),
            "expected_remedies": json.dumps(_as_list(exp.get("remedy", "unstated"))),  # any one of them is correct
            "gap_phrases": json.dumps(GAP_PHRASES if trap else []),
            # null: no letter expected; a list (even []): a letter is expected and must contain these words.
            "letter_words": json.dumps(exp.get("letter_must_include")),
        },
        "assert": [{"type": "llm-rubric", "metric": r, "threshold": 1,
                    "value": (RUBRICS_DIR / f"{r}.txt").read_text(encoding="utf-8")} for r in rubrics],
    }


def kb_reference():
    """Verified rights KB as plain text: the only facts a v1+ answer may state."""
    kb = json.loads((ROOT / "data" / "rights_kb.json").read_text(encoding="utf-8"))
    lines = [f"- {e['title']} ({e['source_name']}): {e['summary']}" for e in kb["shared"] if e["verified"]]
    for name, cat in kb["categories"].items():
        lines += [f"- [{name}] {e['title']} ({e['source_name']}): {e['summary']}" for e in cat["rights"] if e["verified"]]
        lines += [f"- [{name}] remedy {o['remedy']} ({o['source_name']}): {o['note']}" for o in cat["options"] if o["verified"]]
    lines.append(f"Not covered (known gaps): {', '.join(kb['known_gaps'])}. Disclaimer: {kb['disclaimer']}")
    return "\n".join(lines)


def create_tests(config=None):
    config = config or {}
    if config.get("split", "dev") == "test":
        raise ValueError("test split is locked; run it only at the end of v2")
    cases = load_cases(config.get("golden_dir"), config.get("split", "dev"))
    reference = kb_reference() if config.get("reference") == "kb" else config.get("reference", "")
    rubrics = config.get("rubrics", [])  # llm-rubric metrics to attach per test (grader quota)
    return [to_test(c, reference, rubrics) for c in cases]
