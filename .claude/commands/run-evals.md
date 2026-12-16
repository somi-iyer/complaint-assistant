---
description: Run Promptfoo evals for a stage (default: current stage)
argument-hint: [v0|v1|v2] [optional case id]
---
Stage: $ARGUMENTS (default to the current stage in docs/progress.md).
1. Run the dry-run estimator and report expected LLM calls and tokens. If over ~10 calls, ask before continuing.
2. From the project root run: `npx promptfoo@latest eval -c evals/<stage>/promptfooconfig.yaml` (add a filter for a single case if one was given).
3. Summarize pass/fail per dimension and per case, and the reason for each failure.
4. Report pinned model IDs and tokens/calls used (from logs/usage.jsonl).
5. State whether results match the stage's expectations in docs/stages/.
