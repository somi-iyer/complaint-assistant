---
description: End-of-session check: work saved on GitHub, progress.md current, quota left
---
Check only. Do not commit, push or edit anything without asking me first.

1. Saved on GitHub? From the project root run `git status -sb`. Good = exactly `## main...origin/main` and no other lines.
   - Uncommitted files listed: name them and ask whether to commit.
   - `[ahead N]`: say how many commits are not pushed and ask whether to run `git push`.
   - `[behind N]` or no upstream: report it and stop there for this item.
2. Is docs/progress.md current? Read it and check that the "Current step" line matches where we actually are and that the Log has a line dated today (local date). If not, say what is missing and offer the exact text to add.
3. Quota left? Run:
   `.\.venv\Scripts\python.exe -c "from src.llm.usage import today_totals as t; print('agent', t('agent'), 'grader', t('grader'))"`
   Each pair is (real calls, tokens) today; cached and mock calls are not counted, failed calls are. Compare with the limits in `.env`: agent+grader calls vs MAX_CALLS_PER_DAY (90), tokens vs MAX_TOKENS_PER_DAY (180000), grader calls vs MAX_GRADER_CALLS_PER_DAY (18). Show calls left for each, and warn if any is above 70%.

Finish with a three-line summary (GitHub / progress.md / quota), each marked OK or ACTION, and the commands for any action, each in its own code block.
