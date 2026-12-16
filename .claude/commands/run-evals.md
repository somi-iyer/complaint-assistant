---
description: Run Promptfoo evals for a stage (default: current stage)
argument-hint: [v0|v1|v2] [optional case id]
---
Stage: $ARGUMENTS (default to the current stage in docs/progress.md).
1. Run the dry-run estimator and report expected LLM calls and tokens. If over ~10 calls, ask before continuing.
2. From the project root, in ONE PowerShell call (Promptfoo needs x64 Node on this Windows ARM PC, see docs/decisions/0003), run:
   ```
   $env:Path = "C:\Users\Soumya_PC\tools\node-x64;$env:Path"; $env:npm_config_cache = "C:\Users\Soumya_PC\tools\npm-cache-x64"; $env:PROMPTFOO_PYTHON = "$PWD\.venv\Scripts\python.exe"; npx -y promptfoo@latest eval -c evals/<stage>/promptfooconfig.yaml
   ```
   Add a filter for a single case if one was given. For a zero-token run, prefix `$env:AGENT_MODEL = "mock";` and add `--no-cache`. Exit code 100 means some tests failed, not that the run broke.
3. Summarize pass/fail per dimension and per case, and the reason for each failure.
4. Report pinned model IDs and tokens/calls used (from logs/usage.jsonl).
5. State whether results match the stage's expectations in docs/stages/.
