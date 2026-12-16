# 0007 Close v0 with 3 cases instead of ~8
Step 0.4 stops early. The v0 baseline is cases 1-3: late-delivery-01 and wrong-product-01 are fully scored. damaged-defective-01 is scored on 4 of 6 dimensions, because actionability and tone hit Gemini 503 errors; it stays that way.

Why: finishing 0.4 needs ~17 grader calls against a limit of 18 per day (Gemini free tier, 20 RPD). Stopping frees the grader for v1. The owner has 1-2 days in total.

What moves:
- Cases 4 (vague) and 5 (out-of-scope) stay in `data/golden/dev.yaml`, not yet run at v0. They are used from v1.
- Cases 6 (angry tone), 7 (KB-can't-answer trap) and 8 (missing key info) are written in step 1.4 instead.
- The golden dataset target (~24 cases, 18 dev + 6 locked test) does not change.

Trade-off: the v0-to-v2 comparison rests on 3 cases. To widen it later, run the `v0` git tag on more cases (this costs agent and grader calls).
Owner approved 2026-12-16.
