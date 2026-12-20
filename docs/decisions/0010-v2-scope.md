# 0010 v2 scope
v2 is smaller than first planned. The aim is still to show quality improving, within the Gemini free tier (our guard: 18 grader calls a day).

Kept: remedy handling (ask if unstated), complaint letter, session memory with a simple CLI chat, multi-turn cases, tone grading, one run of the locked test set, README demo.

Cut:
- Actionability rubric. The gate is now five dimensions: accuracy, tool usage, hallucination, completeness, tone.
- `get_escalation_channels` and `data/escalation.json`. The grievance officer, helpline and Commission entries are already in the rights KB.
- User feedback (old step 2.5). Decision 0006 no longer applies to v2.

Changed:
- The complaint letter is a fixed template filled in by Python, not written by the model, so the template wording cannot contain invented law.
- Hallucination and tone are graded in one Gemini call per case, with two separate scores. First compare with separate grading on 3-4 cases; if the scores disagree, show the owner before relying on it.
- Claude drafts the 6 locked test cases and the owner approves or edits each one before any v2 tuning. They are run once, at the end of v2.
- The dev set is 16 cases (12 now + 4 multi-turn), not 18, so one full grading round fits in a day.

Trade-offs: no graded measure of how actionable the answers are, and no human check of the grader. Locked cases written by the same assistant that tunes the agent are a weaker test than owner-written ones; the README must say so.
Owner approved 2026-12-18 (cuts to actionability and escalation) and 2026-12-20 (the rest).
