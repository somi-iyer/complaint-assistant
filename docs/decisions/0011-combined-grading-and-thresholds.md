# 0011 v2 combined grading and stage thresholds
At step 2.4 hallucination and tone are graded by one Gemini call per answer (rubric `evals/rubrics/hallucination_tone.txt`), returning two separate scores (1, 0.5 or 0).

How: `evals/load_golden.py` turns `rubrics: [hallucination_tone]` into two Promptfoo `python` assertions (`evals/combined_grader.py:hallucination` and `:tone`). Both send the identical prompt through `src/llm`, so the second is a disk-cache hit (0 tokens). If the call fails, the other assertion does not retry for 5 minutes (owner's 503 rule). `GRADING=separate` swaps in the two separate llm-rubrics (`hallucination.txt`, `tone.txt`) for the comparison run that decision 0010 requires. The locked test split runs only with `EVAL_SPLIT=test` and `UNLOCK_TEST=yes`.

Thresholds: each assertion passes only at score 1 (threshold 1). Stage gate on the 16 dev cases:
- accuracy, tool_usage, completeness, remedy, letter, memory, kb_gap: 16/16;
- hallucination: at least 15/16 at score 1 and none at 0;
- tone: at least 14/16 at score 1 and none at 0.
A grader error is not a score; the case is regraded later, not counted as passed.

Why: 16 cases x 2 separate rubrics = 32 Gemini calls, more than one day's guard (18). The small slack on hallucination and tone allows for grader noise on 0.5 scores, which we have seen paraphrase answers wrongly (progress log 0.3).

Trade-off: one prompt grading two things can let one score influence the other; the comparison on 4 dev cases checks this before relying on it.
Owner approved 2026-12-22.
