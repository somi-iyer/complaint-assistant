# Progress tracker (update after every step)

Current step: **0.1 - not started**

## v0 - do-nothing agent
- [ ] 0.1 One case, plumbing check (pass) + tool-usage check (fails by design). Provider layer, token log, mock model.
- [ ] 0.2 Add Gemini grader with one llm-rubric on the same case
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

## Log
(date - step - what happened - surprises - tokens/calls used)
