---
kind: task
step: 3
delivers: [R1, R5]
size: 2
---
# Task: Give a small intent's requirements as built

## What to build

Plan step 3.

In `src/asdlc/domain/requirements.py`, `requirements` takes `changed: frozenset[str] = frozenset()` after `done`: the slugs of the intents whose change is merged. `_progress` gives `built` when the requirement's intent is in `changed` and has no task file at all. The test is that the intent has no task, not that no task delivers this requirement: an intent with one task or more is worked out as now, including a requirement of it that no task delivers. `src/asdlc/domain/lint.py` calls `requirements(documents)` and needs no change.

Test it in `tests/domain/test_requirements.py`.

## Done when

- A requirement of an intent that is in `changed` and has no task reads as `built`.
- The same intent not in `changed` reads as `planned` or `approved`, as before.
- For an intent with a task and in `changed`, neither a delivered requirement nor an undelivered one changes.
- Each of these has a test.
- `just check` passes, and its output is in the pull request.
