---
kind: task
step: 2
delivers: [R2, R3]
size: 2
---
# Task: Decide which intents have a merged change

## What to build

Plan step 2.

In `src/asdlc/domain/tasks.py`, add `changed_intents(merges, folder="intent/")`. It takes pairs of a merge commit's subject and the files that merge brought or removed, and returns the slugs of the intents whose change is merged: `merged_branches` there reads the subject as `change/<slug>`, and at least one of the merge's files does not start with `folder`. A merge with only documents, or with no file, does not count. Only merges count, so a branch that exists, or a pull request that is open or closed without a merge, adds nothing.

The pairs are what plan step 1 reads from git. This task takes them as plain data and does not wait for that step.

Test it in `tests/domain/test_tasks.py` on plain data.

## Done when

- `changed_intents` returns the slug of a `change/<slug>` merge with a file outside `folder`, for both subject forms `merged_branches` reads.
- A merge of the plan alone, a merge with no file, a `task/` merge and no merges each add nothing, and each has a test, the one with no file included.
- `just check` passes, and its output is in the pull request.
