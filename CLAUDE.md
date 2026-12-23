# CLAUDE.md - Consumer Complaint Assistant

Read this file at the start of every session, then `docs/progress.md`.

## Goal
Build a Consumer Complaint Assistant (India, e-commerce) in three stages (v0, v1, v2), each with Promptfoo evals that show quality improving. The owner is learning and demoing, with 1-2 days total and zero new spend.

## Working agreement (most important)
1. **Plan before code.** Before creating any code or file for a step, present: (a) a short plan, (b) clarifying questions, (c) the list of files you will create. Wait for approval.
2. **Never build ahead.** Work only on the step named in `docs/progress.md`. Do not implement later stages or later increments "while you're there".
3. **Gate after every step:** run evals, check `logs/usage.jsonl`, compare with the prediction in the stage doc, report surprises, then ask before committing.
4. **Keep it lean.** One short docstring per module, minimal comments, no frameworks beyond those listed. No web UI.
5. **Verify, don't guess.** Promptfoo options, model IDs, free-tier limits and Indian consumer law change. Check current docs or official sources, and say what you could not confirm.
6. **Update `docs/progress.md`** at the end of every step.

## Locked decisions (change only with owner approval, and record in docs/decisions/)
- Domain: e-commerce complaints, India only.
- Problem categories: `late_or_no_delivery`, `wrong_product`, `damaged_or_defective`, plus fallback `unclear_or_out_of_scope`. A primary and optional secondary category are allowed.
- Remedies (v2): `refund`, `replacement_exchange`, `repair`, `cancellation`, `compensation`, or `unstated` (agent asks).
- Case status is NOT modeled; the agent infers it from conversation.
- Language: Python (venv in `.venv`). Evals: Promptfoo via `npx promptfoo@latest` (no global install).
- Interface: CLI only. Memory: session JSON file only (no vector store, no cross-session profile).
- LLMs: agent on Groq free tier, grader is Qwen on Groq free tier (different family; decision 0012, Gemini until v2 step 2.4), adapter via LiteLLM behind our own `LLMProvider` interface. Model IDs live only in `config/models.yaml` and are pinned per eval run. Anthropic adapter may exist but stays disabled (no API spend). Do NOT use pooled or auto-routing gateways (non-reproducible evals).
- Mock data only. All tools are local Python functions over local JSON. No real APIs.
- Golden dataset: 22 cases (16 dev, 6 locked test; decision 0010). **Never tune prompts against the locked test cases.**

## Folder map
```
CLAUDE.md                  this file
config/models.yaml         model IDs and temperatures (only place models are named)
data/                      rights_kb.json (mock tools' data)
data/golden/               golden dataset (dev + locked test)
docs/                      requirements, architecture, evals, data design, progress
docs/stages/               v0.md, v1.md, v2.md (specs and step gates)
docs/decisions/            one short file per changed decision
evals/v0|v1|v2/            promptfooconfig.yaml per stage
evals/rubrics/             llm-rubric text files
logs/usage.jsonl           token/call log (git-ignored)
scripts/                   usage report, dry-run estimator
src/llm|tools|memory|agent the application code
tests/                     small pytest checks (no LLM calls)
.claude/commands/          slash commands
```

## Architecture rules (details in docs/architecture.md)
- All LLM calls go through `src/llm` (one wrapper). It logs every call to `logs/usage.jsonl` (timestamp, model, role agent|grader, stage, case_id, input/output tokens, latency) and enforces budget guards from `.env`.
- Every agent run returns `{answer, trace}`. `trace` includes `stage`, `tools_called` (name + args), `llm_calls`, `model`. It exists from v0 so tool-usage evals never need rewiring.
- A `mock` model value must exist for zero-token plumbing tests.

## Token and quota discipline
- Promptfoo cache stays enabled. Prefer deterministic assertions; use `llm-rubric` only where needed.
- Before any run over ~10 calls, run the dry-run estimator and report the expected call count.
- Free tiers limit requests/min, requests/day and tokens/day. Stop and tell the owner if a limit is near.

## Windows notes
- Project path must be short and outside OneDrive (e.g. `C:\dev\complaint-assistant`).
- Prefer `cmd` or fix PowerShell policy: `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- Promptfoo's Python provider must use the venv Python: set `PROMPTFOO_PYTHON` (see `.env.example`) and run from the project root.
- Use forward slashes in YAML paths.

## Commands
`/next-step` start or continue the current step | `/run-evals [stage]` | `/usage-report` | `/add-golden-case` | `/stage-gate` | `/verify-kb`
