---
description: Check whether the current stage is ready to tag
---
Read the current stage doc in docs/stages/. For each gate condition: state met / not met with evidence (eval results, usage numbers). Check that docs/progress.md is updated, no later-stage code exists, thresholds were not lowered to pass, and the locked test set was not used for tuning. If everything is met, propose the git tag and wait for my approval.
