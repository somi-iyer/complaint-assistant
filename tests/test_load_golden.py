"""Zero-token checks for the golden dataset and the Promptfoo test generator."""
import pytest

import json

from evals.load_golden import CATEGORIES, SYNONYMS, create_tests, load_cases


@pytest.mark.parametrize("split, count", [("dev", 16), ("test", 6)])
def test_cases_are_valid(split, count):  # structure only: locked test cases are never run here
    cases = load_cases(split=split)
    assert len(cases) == count
    ids = [c["id"] for c in cases]
    assert cases and len(ids) == len(set(ids))
    for c in cases:
        exp = c["expected"]
        assert c["why"] and c["turns"][0]["user"]
        assert exp["category"] in CATEGORIES
        assert set(exp["options_must_include"] + exp["next_steps_must_include"]
                   + exp["options_must_not_include"]) <= SYNONYMS.keys()
        assert exp["secondary_category"] in CATEGORIES | {None}
        assert bool(exp["rights_must_cite"]) == (exp["category"] != "unclear_or_out_of_scope")


def test_generator_skips_test_split_and_refuses_it(tmp_path):
    (tmp_path / "x.yaml").write_text(
        "- {id: a, split: dev, why: w, turns: [{user: hi}], expected: {category: unclear_or_out_of_scope}}\n"
        "- {id: b, split: test, why: w, turns: [{user: hi}], expected: {category: wrong_product}}\n")
    tests = create_tests({"golden_dir": str(tmp_path), "reference": "r"})
    assert [t["vars"]["case_id"] for t in tests] == ["a"]
    assert tests[0]["vars"]["expected_tools"] == "classify_complaint" and tests[0]["vars"]["must_include"] == []
    with pytest.raises(ValueError):
        create_tests({"split": "test"})


def test_kb_reference_lists_verified_facts():
    ref = create_tests({"reference": "kb"})[0]["vars"]["reference"]
    assert "4(5)" in ref and "remedy refund" in ref and "Not covered" in ref


def test_accuracy_and_gap_vars():
    tests = {t["vars"]["case_id"]: t for t in create_tests({"reference": "r"})}
    multi = tests["multi-category-01"]["vars"]
    assert json.loads(multi["expected_categories"]) == ["damaged_or_defective", "late_or_no_delivery"]
    assert [r["id"] for r in json.loads(multi["rights_in"])] == ["defect-take-back-refund", "late-take-back-refund"]
    assert all(r["text"] and r["source"] for r in json.loads(multi["rights_in"]))
    assert json.loads(tests["kb-gap-01"]["vars"]["expected_remedies"]) == ["compensation", "refund"]
    late = tests["late-delivery-01"]["vars"]
    assert json.loads(late["expected_remedies"]) == ["unstated"]
    assert [i["item"] for i in json.loads(late["options_out"])] == ["replacement exchange", "repair"]
    assert json.loads(tests["kb-gap-01"]["vars"]["gap_phrases"])          # trap case
    assert json.loads(tests["out-of-scope-01"]["vars"]["gap_phrases"]) == []  # unclear: not a trap
    assert tests["late-delivery-01"]["assert"] == []                      # rubrics opt-in
    assert json.loads(late["letter_words"]) is None                       # no letter expected
    assert "SH-20931" in json.loads(tests["wrong-product-01"]["vars"]["letter_words"])


def test_rubrics_attached_per_test():
    t = create_tests({"reference": "r", "rubrics": ["hallucination"]})[0]
    assert [(a["type"], a["metric"]) for a in t["assert"]] == [("llm-rubric", "hallucination")]
    assert "{{reference}}" in t["assert"][0]["value"]


def test_combined_rubric_and_separate_override(monkeypatch):
    t = create_tests({"reference": "r", "rubrics": ["hallucination_tone"]})[0]
    assert [(a["type"], a["metric"], a["value"]) for a in t["assert"]] == [
        ("python", "hallucination", "file://../combined_grader.py:hallucination"),
        ("python", "tone", "file://../combined_grader.py:tone")]
    monkeypatch.setenv("GRADING", "separate")
    t = create_tests({"reference": "r", "rubrics": ["hallucination_tone"]})[0]
    assert [(a["type"], a["metric"]) for a in t["assert"]] == [("llm-rubric", "hallucination"), ("llm-rubric", "tone")]


def test_test_split_needs_unlock(monkeypatch):
    monkeypatch.setenv("EVAL_SPLIT", "test")
    with pytest.raises(ValueError):
        create_tests({"reference": "r"})
    monkeypatch.setenv("UNLOCK_TEST", "yes")
    assert len(create_tests({"reference": "r"})) == 6
