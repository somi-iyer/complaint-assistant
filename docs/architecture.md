# Architecture

## LLM layer (`src/llm`)
- `LLMProvider` interface: `complete(messages, tools=None, role, stage, case_id) -> LLMResponse(text, tool_calls, input_tokens, output_tokens, model)`.
- Implementation uses LiteLLM; a `mock` implementation returns canned text and fake token counts.
- Model chosen from `config/models.yaml` (env override allowed). Swapping providers must need zero code changes.
- Usage logger appends one JSON line per call to `logs/usage.jsonl`. Budget guard reads today's totals from that file and refuses calls past `MAX_CALLS_PER_DAY` / `MAX_TOKENS_PER_DAY` with a clear message.

## Agent (`src/agent`)
- `run_agent(user_message, session_id=None, case_id=None) -> {answer, trace}`.
- v0: single LLM call, no tools. v1: tool-calling loop (classify, lookup rights), then one call for the friendly parts; code inserts the legal facts word for word from the KB (decision 0009). v2: adds next-step tools and memory.

## Tools (`src/tools`) - all mock, local JSON
- v1: `classify_complaint(category, secondary_category=None)` (check-and-record: the agent LLM picks the category, the tool validates it against the locked list; no LLM call), `lookup_consumer_rights(category)` (plain dictionary lookup in `data/rights_kb.json`; returns that category's rights and options plus the shared block).
- v2: `get_escalation_channels` (reads `data/escalation.json`), `draft_complaint_letter`.
- Tools return structured dicts and never invent data outside the JSON files.

## Memory (`src/memory`)
- One JSON file per session in `data/sessions/` (git-ignored): complaint, category, remedy, details collected, steps already suggested.

## Promptfoo integration
- A Python provider file in `evals/` calls `run_agent` and returns `output` plus `metadata.trace`, and token usage.
- JavaScript assertions read the trace for tool-usage checks. Verify the exact assertion `context` fields in current Promptfoo docs before relying on them.
- Grader model is configured separately from the agent model.
