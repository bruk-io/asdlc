---
kind: task
step: 6
delivers: []
depends: [01-try-claude-process-groups, 04-record-interrupted-run]
size: 1
---
# Task: Say in README.md what an interrupted run leaves

## What to build

Step 6 of `intent/interrupted-eval-run-recorded/plan.md`. In the eval paragraphs of `README.md` (under "Measures and evals"), say that:

- an interrupted run is recorded as `failed` with the reason `interrupted`, at the cost `claude` printed or else the run's limit, and counts as not passed;
- SIGKILL and a loss of power are not covered;
- a program that leaves its process group survives.

Read what task 01 wrote in `docs/eval-isolation.md`. If `claude` puts its tools' commands in groups of their own, also say that those are left running.

## Done when

- `README.md` says what verdict, reason and cost an interrupted run is recorded with, and that it counts as not passed.
- `README.md` says SIGKILL and a loss of power are not covered, and that a program that leaves its process group survives.
- What `README.md` says about the commands of `claude`'s tools agrees with what `docs/eval-isolation.md` records.
- `just check` exits 0.
