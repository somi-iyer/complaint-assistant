"""Zero-token checks for the golden dataset and the Promptfoo test generator."""
import pytest

from evals.load_golden import CATEGORIES, SYNONYMS, create_tests, load_cases


def test_dev_cases_are_valid():
    cases = load_cases()
    ids = [c["id"] for c in cases]
    assert cases and len(ids) == len(set(ids))
    for c in cases:
        exp = c["expected"]
        assert c["why"] and c["turns"][0]["user"]
        assert exp["category"] in CATEGORIES
        assert set(exp["options_must_include"] + exp["next_steps_must_include"]) <= SYNONYMS.keys()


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
