---
description: Add one golden-dataset case with approval
argument-hint: <short description of the scenario>
---
Scenario: $ARGUMENTS
1. Read docs/data-design.md for the schema and target mix; check data/golden/ for what exists.
2. Propose ONE case (complaint text, expected fields, a one-line `why`, split dev or test, group). For test cases, remind me they are locked.
3. Wait for my edits/approval, then append it to the right file in data/golden/.
4. Never edit existing test-split cases without my explicit instruction.
