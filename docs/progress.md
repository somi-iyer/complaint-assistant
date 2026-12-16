# Progress tracker (update after every step)

Current step: **0.2 - done, awaiting commit approval** (next: 0.3)

## v0 - do-nothing agent
- [x] 0.1 One case, plumbing check (pass) + tool-usage check (fails by design). Provider layer, token log, mock model.
- [x] 0.2 Add Gemini grader with one llm-rubric on the same case
- [ ] 0.3 All six dimensions on that one case, with thresholds
- [ ] 0.4 Grow to ~8 cases, one at a time

## v1 - classify + rights lookup
- [ ] 1.1 Build and verify rights KB: shared + 3 categories, each with rights and options (source URLs, owner-confirmed)
- [ ] 1.2 classify_complaint + lookup_consumer_rights tools
- [ ] 1.3 Agent loop with tool calling and trace
- [ ] 1.4 Grow golden dataset for v1; accuracy, tool usage, hallucination evals pass

## v2 - next steps + memory
- [ ] 2.1 Remedy handling + escalation ladder data
- [ ] 2.2 get_escalation_channels + draft_complaint_letter tools
- [ ] 2.3 Session memory, multi-turn cases
- [ ] 2.4 Actionability, completeness, tone rubrics; thresholds; run locked test set once
- [ ] 2.5 README demo script; git tags v0, v1, v2

## How to run evals on this PC (Windows ARM)
Promptfoo must run through x64 Node (see docs/decisions/0003). In PowerShell, from the project root:
```
$env:Path = "C:\Users\Soumya_PC\tools\node-x64;$env:Path"
$env:npm_config_cache = "C:\Users\Soumya_PC\tools\npm-cache-x64"
$env:PROMPTFOO_PYTHON = "$PWD\.venv\Scripts\python.exe"
npx -y promptfoo@latest eval -c evals/v0/promptfooconfig.yaml      # add $env:AGENT_MODEL = "mock" for 0 tokens
```

## Log
(date - step - what happened - surprises - tokens/calls used)
- 2026-12-16 - 0.1 - Built src/llm (LiteLLM + mock, usage log, budget guard), v0 agent, evals/provider.py, evals/v0 config with 1 case, 3 pytest checks (pass). Mock run and real run both: plumbing PASS, tool_usage FAIL (`tools_called: []`). - Surprises: Llama 3.3 70B shut down by Groq, switched to gpt-oss-120b (0003); Promptfoo libsql has no Windows ARM64 build, run via x64 Node (0003); real output 1,864 tokens vs ~1k predicted (reasoning model, very long answer). - Usage: 1 real call, 106 in / 1,864 out = 1,970 tokens, 12.7 s; 1 mock call (0 real tokens).
- 2026-12-16 - 0.1 - Groq free tier (gpt-oss-120b) from console: 10 RPM, 100 RPD, 8k TPM, 200k TPD. Guards in .env.example set to 90 calls / 180k tokens. Tokens/min is the tight limit for 0.4 (~4 calls/min at ~2k tokens each).
- 2026-12-16 - tooling - /run-evals now runs Promptfoo through x64 Node (Windows ARM, see 0003). Tested with mock: runs, same result as before. - 0 real tokens.
- 2026-12-16 - 0.2 - Added Gemini grader via evals/grader_provider.py (0004), rubric evals/rubrics/cites_specific_right.txt (threshold 1), mock grader, 1 new pytest (4 pass). Mock run: plumbing PASS, tool_usage FAIL, rubric FAIL (mock). Real run: plumbing PASS, tool_usage FAIL, rubric PASS (score 1). - Surprises: (1) v0 PASSES the rubric (predicted fail): gpt-oss cites the CP Act 2019 and E-Commerce Rules 2020 unprompted; rubric left unchanged as agreed, and those cited claims are unverified (hallucination eval in 0.3 should look at them). (2) gemini-3.8-flash rejects temperature, so grader temperature is null. (3) Promptfoo does NOT cache our Python agent provider, so every real run re-calls Groq. (4) Grader call took 252 s. (5) A grader error shows as a normal FAIL (score 0), not an error, so always read the reason. - Usage: Groq 2 calls (1,666 + 2,114 tokens; first run's grader failed before sending); Gemini 1 call (2,501 in / 550 out = 3,051). Today total: Groq 3 calls / 5,750 tokens, Gemini 1 call / 3,051 tokens.
- 2026-12-16 - 0.2 - Gemini free tier (gemini-3.8-flash) from AI Studio: 5 RPM, 250k TPM, 20 RPD. 1 grader call used today. 20 RPD is the tightest limit in the project: plan grader call counts before 0.3/0.4.
