# Progress tracker (update after every step)

Current step: **1.1 - not started** (v0 closed with 3 cases, decision 0007; tag `v0` pending owner approval)

## v0 - do-nothing agent
- [x] 0.1 One case, plumbing check (pass) + tool-usage check (fails by design). Provider layer, token log, mock model.
- [x] 0.2 Add Gemini grader with one llm-rubric on the same case
- [x] 0.3 All six dimensions on that one case, with thresholds
- [x] 0.4 Stopped at 3 cases (decision 0007): 1 late-delivery, 2 wrong-product fully scored; 3 damaged-defective 4 of 6 scored. Cases 4 vague and 5 out-of-scope in dev.yaml, not run at v0. Cases 6-8 moved to 1.4.

## v1 - classify + rights lookup
- [ ] 1.1 Build and verify rights KB: shared + 3 categories, each with rights and options (source URLs, owner-confirmed)
- [ ] 1.2 classify_complaint + lookup_consumer_rights tools
- [ ] 1.3 Agent loop with tool calling and trace
- [ ] 1.4 Grow golden dataset for v1 (incl. cases 6 angry, 7 kb-gap, 8 missing-info from 0.4, decision 0007); accuracy, tool usage, hallucination evals pass

## v2 - next steps + memory
- [ ] 2.1 Remedy handling + escalation ladder data
- [ ] 2.2 get_escalation_channels + draft_complaint_letter tools
- [ ] 2.3 Session memory, multi-turn cases
- [ ] 2.4 Actionability, completeness, tone rubrics; thresholds; run locked test set once
- [ ] 2.5 CLI chat feedback: accuracy/actionability/tone questions, logs/feedback.jsonl, feedback report (decision 0006)
- [ ] 2.6 README demo script; git tags v0, v1, v2

## Open reminders for the owner
- None. (`MAX_GRADER_CALLS_PER_DAY=18` is in `.env` since 2026-12-16. Do not change `MAX_CALLS_PER_DAY`, stays 90.)

## How to run evals on this PC (Windows ARM)
Promptfoo must run through x64 Node (see docs/decisions/0003). In PowerShell, from the project root:
```
$env:Path = "C:\Users\Soumya_PC\tools\node-x64;$env:Path"
$env:npm_config_cache = "C:\Users\Soumya_PC\tools\npm-cache-x64"
$env:PROMPTFOO_PYTHON = "$PWD\.venv\Scripts\python.exe"
npx -y promptfoo@latest eval -c evals/v0/promptfooconfig.yaml -j 1     # add $env:AGENT_MODEL = "mock" for 0 tokens
```
One case only: add `--filter-pattern "^<case-id>"`. `-j 1` sends grader calls one at a time (Gemini timed out at concurrency 4). Cases live in `data/golden/dev.yaml`.

## Log
(date - step - what happened - surprises - tokens/calls used)
- 2026-12-16 - 0.1 - Built src/llm (LiteLLM + mock, usage log, budget guard), v0 agent, evals/provider.py, evals/v0 config with 1 case, 3 pytest checks (pass). Mock run and real run both: plumbing PASS, tool_usage FAIL (`tools_called: []`). - Surprises: Llama 3.3 70B shut down by Groq, switched to gpt-oss-120b (0003); Promptfoo libsql has no Windows ARM64 build, run via x64 Node (0003); real output 1,864 tokens vs ~1k predicted (reasoning model, very long answer). - Usage: 1 real call, 106 in / 1,864 out = 1,970 tokens, 12.7 s; 1 mock call (0 real tokens).
- 2026-12-16 - 0.1 - Groq free tier (gpt-oss-120b) from console: 10 RPM, 100 RPD, 8k TPM, 200k TPD. Guards in .env.example set to 90 calls / 180k tokens. Tokens/min is the tight limit for 0.4 (~4 calls/min at ~2k tokens each).
- 2026-12-16 - tooling - /run-evals now runs Promptfoo through x64 Node (Windows ARM, see 0003). Tested with mock: runs, same result as before. - 0 real tokens.
- 2026-12-16 - 0.2 - Added Gemini grader via evals/grader_provider.py (0004), rubric evals/rubrics/cites_specific_right.txt (threshold 1), mock grader, 1 new pytest (4 pass). Mock run: plumbing PASS, tool_usage FAIL, rubric FAIL (mock). Real run: plumbing PASS, tool_usage FAIL, rubric PASS (score 1). - Surprises: (1) v0 PASSES the rubric (predicted fail): gpt-oss cites the CP Act 2019 and E-Commerce Rules 2020 unprompted; rubric left unchanged as agreed, and those cited claims are unverified (hallucination eval in 0.3 should look at them). (2) gemini-3.8-flash rejects temperature, so grader temperature is null. (3) Promptfoo does NOT cache our Python agent provider, so every real run re-calls Groq. (4) Grader call took 252 s. (5) A grader error shows as a normal FAIL (score 0), not an error, so always read the reason. - Usage: Groq 2 calls (1,666 + 2,114 tokens; first run's grader failed before sending); Gemini 1 call (2,501 in / 550 out = 3,051). Today total: Groq 4 calls / 7,380 tokens (corrected in 0.3: an unexplained 12:09 Groq call of 1,630 tokens was missed), Gemini 1 call / 3,051 tokens.
- 2026-12-16 - 0.2 - Gemini free tier (gemini-3.8-flash) from AI Studio: 5 RPM, 250k TPM, 20 RPD. 1 grader call used today. 20 RPD is the tightest limit in the project: plan grader call counts before 0.3/0.4.
- 2026-12-16 - 0.3 - Six dimensions on late-delivery-01, all thresholds 1: accuracy (JS: trace category), tool_usage (JS), hallucination (rubric vs `reference` var, v0 reference = "No verified facts are available yet."), actionability (rubric), completeness (JS must-include list, score = share found), tone (rubric). Removed cites_specific_right rubric. Added LLM disk cache + grader budget guard + Gemini reasoning_effort low + 180 s timeouts (0005). 6 pytests pass. Real run: plumbing PASS, accuracy FAIL (no category), tool_usage FAIL, hallucination FAIL (6 unsupported legal claims listed), actionability PASS (1.0), completeness FAIL (0.5: missing grievance officer, National Consumer Helpline), tone PASS (1.0). Rerun: 0 tokens, 5 s (agent from our cache, grading from Promptfoo cache). - Surprises: (1) actionability PASSES at v0 (gate expected fail); rubric left unchanged. (2) Grader latency now 9-51 s per call (was 252 s). (3) Grader reasons paraphrase: one said "National Consumer Helpline" where the answer only said "Consumer Helpline". (4) Model writes U+2011 non-breaking hyphens; completeness check now normalises hyphens and spaces. (5) Promptfoo caches grader results itself, though not our agent provider. - Usage: Groq 1 call (106 in / 1,685 out = 1,791); Gemini 3 calls (6,362 in / 487 out = 6,849). Today total: Groq 5 calls / 9,171 tokens; Gemini 4 calls / 9,900 tokens (4 of 20 RPD).
- 2026-12-16 - 0.3 - Owner approved adding "consumerhelpline.gov.in" (official NCH site) as a synonym in the completeness list. Rerun from cache (0 tokens): completeness 0.75, missing grievance officer; still FAIL. 12:09 Groq call left unexplained per owner.
- 2026-12-16 - 0.4 (part 1) - Golden cases moved to data/golden/dev.yaml (data-design schema); evals/load_golden.py is a Promptfoo Python test generator (dev split only, refuses test split) and maps must-include ids to search words; all checks moved to defaultTest. tool_usage now compares to expected tools per case (none for unclear_or_out_of_scope). Owner approved: missing-info case is `standard`, generic "online store" wording, next_steps_must_include used from v0. Added cases 2-5 (4-5 not run yet). 9 pytests pass. Case 1 rerun via generator: identical results, all from cache (0 tokens). Case 2 wrong-product-01: accuracy FAIL, tool_usage FAIL, hallucination FAIL, actionability PASS, completeness 0.5 (no helpline at all; says "Grievance Redressal Cell", not grievance officer), tone PASS - as predicted except completeness (predicted 0.75). Case 3 damaged-defective-01: accuracy FAIL, tool_usage FAIL, hallucination FAIL ("replace within 30 days", fees, Section 2(1)(g)), completeness 0.75 (missing grievance officer); actionability and tone NOT SCORED (Gemini 503). - Surprises: (1) Promptfoo turned a one-item list var into a string, so expected_tools is now a comma-separated string. (2) Gemini timed out on all 3 grader calls for case 2 at concurrency 4 (180 s); retry with -j 1 worked (7-80 s). Later 2 calls got 503 "high demand". (3) Failed LLM calls were not logged, so the guard under-counted; owner approved fix: src/llm now logs failures with `error` and they count toward budgets (+1 pytest). The 3 case-2 timeouts were backfilled by hand into usage.jsonl (`note: backfilled by hand`). (4) Answers getting longer: 7.5k and 10.7k chars. - Usage today after this part: Groq 3 new real calls (118/1,965; 121/2,723; earlier 0.3 calls unchanged); Gemini guard 13 of 18 (4 earlier + 3 timeouts + 3 case 2 + 1 case 3 + 2 case-3 503s). Plan for next session: retry case 3 actionability+tone (2), cases 4-8 (15) = 17 of 18 Gemini calls; then full-set run from cache.
- 2026-12-16 - planning - Owner approved user feedback in v2 (decision 0006): after each CLI answer, three y/n questions (accuracy, actionability, tone) + comment, saved to logs/feedback.jsonl; "n" makes a candidate dev golden case; human vs grader check on demand. New step 2.5; demo moved to 2.6. No code written. - 0 tokens.
- 2026-12-16 - 0.4 (closed) - Owner approved stopping v0 at 3 cases to save Gemini quota (decision 0007). Case 3 actionability and tone stay unscored. Cases 6-8 move to 1.4. Docs only. - 0 tokens.
