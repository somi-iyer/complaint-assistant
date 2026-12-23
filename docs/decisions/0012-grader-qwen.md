# 0012 Grader switched from Gemini to Qwen on Groq
From step 2.4 the grader is `groq/qwen/qwen3.8-27b` (temperature 0, `reasoning_effort: none`) instead of `gemini/gemini-3.8-flash`. All 16 v2 dev cases are regraded with it; grades from two graders are never mixed in one gate.

Why: Gemini free-tier calls kept failing (43 of 110 logged calls by 2026-12-23 09:27; then 503s on 3.8 and once on 3.6 Flash). Qwen works with the existing Groq key, costs nothing and is a different family from the agent (gpt-oss).

Checked before switching (2026-12-23, 7 calls):
- Thinking on: agreed with Gemini (1/1) on angry-01 and damaged-defective-01; the third call hit Groq's limit of 1000 output tokens/min for this model, so thinking is off.
- Thinking off, on altered copies of the angry-01 answer (hallucination / tone): three invented legal claims 0/1; rude opening that promises a refund 1/0; one subtle cancellation-fee slip 0.5/1. All as expected.

Regrade result: all 16 dev cases, hallucination 16/16 at 1, tone 15/16 at 1 (one 0.5); same scores as Gemini on the 4 cases both graded.

Also: `MAX_GRADER_CALLS_PER_DAY` goes from 18 (Gemini's limit) to 40. Thresholds (decision 0011) are unchanged. The unfinished multi-turn-02 combined-vs-separate comparison is dropped: it was about Gemini, and the altered answers show the two scores move separately.

Trade-off: v0 and v1 were graded by Gemini. Their gates and tags stand, but hallucination and tone scores are not directly comparable with v2. Rerunning v0/v1 configs now uses Qwen. The model is a Groq preview and may be withdrawn; Groq's docs do not clearly say which plan the 100 requests/day belongs to.
Alternatives: OpenRouter free models (new account, a gateway), Cerebras (needs a payment method, trial credit only).
Owner approved 2026-12-23.
