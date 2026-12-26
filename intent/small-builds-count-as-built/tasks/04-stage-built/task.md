---
kind: task
step: 4
delivers: [R4, R5]
size: 2
---
# Task: List a small intent with a merged change at the stage built

## What to build

Plan step 4.

In `src/asdlc/domain/tasks.py`, `intents` takes `changed: frozenset[str] = frozenset()`, the slugs of the intents whose change is merged, and hands `_stage` whether the intent is in it. `_stage` keeps its order: `closed` first, then the two answers for an intent with tasks, then `built` for a changed intent with no task, then `plan`, `spec` and `intent`.

Test it in `tests/domain/test_tasks.py`.

## Done when

- An intent in `changed` with no task has the stage `built`.
- A closed intent in `changed` has the stage `closed`.
- An intent with tasks in `changed` has the stage it had before.
- Each of these has a test.
- `just check` passes, and its output is in the pull request.
