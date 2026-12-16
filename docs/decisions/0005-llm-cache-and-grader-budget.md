# 0005 LLM cache and grader budget
Gemini's free tier allows only 20 grader requests a day, and Promptfoo does not cache our Python agent provider. So `src/llm` now:
- caches every real response on disk (`.cache/llm/`, git-ignored), keyed on model, settings, messages and tools. Cache hits are logged with `"cached": true` and 0 tokens and do not count toward budgets. `LLM_CACHE=0` forces fresh calls.
- has a separate grader guard, `MAX_GRADER_CALLS_PER_DAY` (default 18), on top of the shared call and token guards.
Grader also gets `reasoning_effort: low` (Gemini 3 Flash defaults to high thinking; one call took 252 s) and both roles get `timeout: 180` (LiteLLM default is 6000 s). Owner approved 2026-12-16.
Consequence: rerunning an unchanged eval costs nothing and returns the same answers; to sample a fresh answer, run with `LLM_CACHE=0`.
