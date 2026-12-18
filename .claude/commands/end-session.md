---
description: End-of-session check: work saved on GitHub, leftover branches, progress.md current, quota left
---
Check only. Do not commit, push or edit anything without asking me first.

1. Saved on GitHub? From the project root run `git fetch --prune`, then `git status -sb`.
   - On main: good = exactly `## main...origin/main` and no other lines.
   - On a step branch: say which, whether it is pushed, and whether its PR is merged. If not merged, remind me to open/merge the PR (ask before merging, per branch-per-step).
   - Uncommitted files listed: name them and ask whether to commit.
   - `[ahead N]`: say how many commits are not pushed and ask whether to run `git push`.
   - `[behind N]` or no upstream: report it and stop there for this item.
2. Leftover branches? Run `git branch --merged main` and `git branch -r --merged origin/main`. List any branch other than main that is already merged (local or on GitHub) and offer the delete commands. Also run `git stash list`; if not empty, list the stashes and ask what to do. Never delete without asking.
3. Is docs/progress.md current? Read it and check that the "Current step" line matches where we actually are and that the Log has a line dated today (local date). If not, say what is missing and offer the exact text to add.
4. Quota left? Run:
   `.\.venv\Scripts\python.exe -c "from src.llm.usage import today_totals as t; print('agent', t('agent'), 'grader', t('grader', 'America/Los_Angeles'))"`
   Each pair is (real calls, tokens); cached and mock calls are not counted, failed calls are. Agent (Groq) counts by local date; grader (Gemini) by Pacific date, as Google's free-tier day resets at midnight Pacific (13:30 IST). Compare with the limits in `.env`: agent calls vs MAX_CALLS_PER_DAY (90), agent tokens vs MAX_TOKENS_PER_DAY (180000), grader calls vs MAX_GRADER_CALLS_PER_DAY (18). Grader calls do not count toward the 90. Show calls left for each, and warn if any is above 70%.

Finish with a four-line summary (GitHub / Branches / progress.md / quota), each marked OK or ACTION, and the commands for any action, each in its own code block.
