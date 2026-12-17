# 0008 v1 grades only the hallucination rubric
At step 1.4 the v1 eval attaches only the `hallucination` llm-rubric. Actionability and tone are not graded at v1.

Why: 12 dev cases x 3 rubrics = 36 Gemini calls, against our guard of 18 per day (free tier 20 RPD). Hallucination is the only rubric v1 must pass (docs/stages/v1.md); actionability and tone are "measured, not required" until v2.

How: rubrics are now attached per test by `evals/load_golden.py` from the config list `rubrics:` (e.g. `[hallucination]`). Setting `rubrics: [hallucination, actionability, tone]` turns the others back on. v0 config is unchanged.

Also in 1.4 (deterministic, 0 tokens):
- accuracy = category set (primary + secondary, either order) correct AND options_must_include mentioned AND no options_must_not_include mentioned.
- kb_gap: trap cases (kb_can_answer false, real category) must contain a gap phrase ("verified information", "do not have", ...).

Trade-off: v1 has no actionability/tone numbers to compare with v0 and v2; they are graded in v2.
Owner approved 2026-12-17.
