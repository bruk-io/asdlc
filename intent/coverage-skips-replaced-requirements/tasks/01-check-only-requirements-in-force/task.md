---
kind: task
step: 1
delivers: [R2, R3, R4]
size: 2
---
# Task: Report no missing step for a requirement that is not in force

## What to build

Step 1 of the plan. Today `asdlc document check` reports `no step delivers <id>` for every requirement of a plan's spec, including one that a later spec replaced or retired, or one of a closed intent.

In `src/asdlc/domain/lint.py`, change the loop over `plans` near the end of `lint` that reports `no step delivers <id>`. It goes through the ids in `known` alone today. Take each `Requirement` in `known` with its id, and report it only when its `standing` is `Standing.IN_FORCE`, it belongs to the plan's intent and no step delivers it. Import `Standing` beside `requirements` from `asdlc.domain.requirements`. `requirements()` in `src/asdlc/domain/requirements.py` already works the standing out from every spec and `closed.md`, so nothing more is read.

Leave two things as they are: the `delivers` rule, for plans and for tasks, which asks only that a named requirement is in some spec, and the `no task was cut from <step>` finding.

In `tests/domain/test_lint.py`, which already has `found()` and an intent `old` with `R1` and `R2`, add unit tests:

- a plan for `old` that delivers only `R1` is clean when a second intent's spec replaces `old.R2`, when a second intent's spec has `retires: [old.R2]`, and when `old` has a `closed.md` with a reason under `## Why`, this last one with a plan that delivers nothing;
- with three requirements in `old`'s spec, one of them replaced, a plan that leaves out both the replaced one and one still in force gets one `coverage` finding, and its message names the one in force;
- a plan and a task that deliver a replaced requirement are clean.

## Done when

- A plan that leaves out a replaced, a retired or a closed intent's requirement gets no `no step delivers` finding for it, and a test in `tests/domain/test_lint.py` shows each of the three.
- A plan that leaves out a requirement in force still gets `no step delivers` for it, and a test shows that beside a replaced one that is not reported.
- A plan and a task that name a replaced requirement get no finding, and a test shows it.
- `test_every_requirement_reaches_a_step_and_every_step_a_task` passes unchanged.
- `just check` exits zero.
