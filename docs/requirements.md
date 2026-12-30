# Requirements summary

- Consumer Complaint Assistant for e-commerce complaints in India, built in stages v0, v1, v2.
- LLM easily swappable; tools and memory present; built with Claude Code; evals with Promptfoo showing thresholds and rubrics.
- Owner creates mock data, mock tools and the golden dataset (Claude assists). No new subscriptions or spend; free tiers only.
- The owner has a Claude subscription (for Claude Code), but Claude API calls are billed separately and are not used here.
- Token and call usage must be monitored (usage log, budget guards, usage report, dry-run estimator).
- Timeline: 1-2 days. Keep scope small; CLI only - The timeline was actually not met due to free tier limitations
- Owner works on Windows. Node.js LTS and Python are installed.
