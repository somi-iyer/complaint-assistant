# 0006 User feedback after each answer (v2)
The CLI chat asks the user for feedback after each answer, so that real conversations improve the golden dataset and check the grader. It is built in v2 as new step 2.5, after session memory (2.3), because there is no chat loop before then. The demo step becomes 2.6.

What the CLI asks (each y / n / Enter to skip), then an optional one-line comment:
- accuracy: "Did I understand your problem correctly?"
- actionability: "Do you know what to do next?"
- tone: "Was the tone OK?"

Storage: one line per rated answer in `logs/feedback.jsonl` (already git-ignored by `logs/*.jsonl`): timestamp, session_id, stage, model, the three answers, comment, and the agent's `trace`. Phone numbers, emails and order IDs are masked before saving. No new framework and no cross-session profile.

How feedback is used:
- A "n" on any question makes the conversation a *candidate* dev golden case. It is added only through `/add-golden-case` with owner approval and personal details removed. Never added to the locked test set.
- `scripts/feedback_report.py` shows the share of "y" per question, by stage, and lists the "n" comments.
- Grader check: for rated answers, compare the human y/n with the grader's score on the same dimension. Run on demand for a few answers only; each one costs grader calls and counts toward `MAX_GRADER_CALLS_PER_DAY`.

Out of scope: following up on whether the complaint was resolved (needs memory across sessions), and feedback in a web UI.
Owner approved 2026-12-16.
