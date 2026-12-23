# Evals (Promptfoo)

| Dimension | How | Stage it should pass |
|---|---|---|
| Accuracy | deterministic: category, expected right ids, expected options for the category (v2: chosen remedy) | v1 |
| Tool usage | JS assertion on `trace.tools_called` (right tool, right args, no extras) | v1 |
| Hallucination prevention | every cited right id/name exists in KB (deterministic) + llm-rubric for fabricated claims; trap cases must admit the gap | v1 |
| Actionability | llm-rubric; graded at v0 only, cut from v2 (decision 0010) | - |
| Completeness | deterministic: must-include checklist from the golden case | v2 |
| Tone | llm-rubric (v2: same grader call as hallucination, separate score): empathetic, calm, plain language, no legal overclaiming | v2 |

Rules:
- Prefer deterministic assertions; use `llm-rubric` only where judgment is needed. Rubric text lives in `evals/rubrics/` with explicit scoring anchors.
- Grader model differs from the agent model and is pinned in `config/models.yaml` (Gemini for v0 and v1, Qwen from step 2.4; decision 0012).
- Thresholds are set per stage in each `promptfooconfig.yaml`. v2 stage thresholds: decision 0011. v0 is expected to fail; do not lower thresholds to make a stage pass, fix the agent instead.
- Dev set (16) is for iteration. Test set (6) is locked and run once at the end of v2.
- Record model IDs and token totals with every reported result.
- Verify current Promptfoo syntax (Python provider, JS assertion context, thresholds, caching) in its docs before using it.
