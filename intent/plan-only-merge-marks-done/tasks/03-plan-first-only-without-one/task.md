---
kind: task
step: 3
delivers: [R6]
size: 2
---
# Task: Ask for the plan first only when main has none

## What to build

Step 3 of `intent/plan-only-merge-marks-done/plan.md`, which delivers R6 of the spec beside it: `task stop` holds a task of size 8 to a first commit of its plan alone only when `main` does not have that plan yet.

- `src/asdlc/domain/build.py`: `faults` takes whether the task's plan is on `main`. The rule that a task of size 8 starts with its own plan alone applies only when it is not. The rule about the intent's `plan.md` is unchanged.
- `src/asdlc/cli.py`: `_faults` passes `task.has_plan`, which is read from the documents on the remote's `main`.

## Done when

- A task of size 8 whose first commit after the start is code is at fault with no plan of its own on `main`, and not with one (`tests/domain/test_build.py`).
- `task stop` marks ready the draft of such a task whose plan is on `main` (`tests/test_task_stop.py`).
- A commit that changes the intent's `plan.md` and no file outside `intent/` is still at fault.
- `just check` passes.
