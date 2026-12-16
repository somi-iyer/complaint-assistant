---
description: Summarize token and call usage from logs/usage.jsonl
---
Run scripts/usage_report.py (create it with approval if it does not exist yet). Show totals for today and all time, grouped by stage, model and role (agent vs grader), the five most expensive test cases, and remaining headroom versus MAX_CALLS_PER_DAY and MAX_TOKENS_PER_DAY from .env. Warn if usage is above 70% of either limit.
