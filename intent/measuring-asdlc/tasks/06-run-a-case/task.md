---
kind: task
step: 6
delivers: [R11, R12, R16, R18, R19]
depends: [01-try-isolation, 05-eval-cases]
size: 8
---
# Task: Run an eval case in an isolated copy

## What to build

Step 6 of the plan, all of it: `src/asdlc/io/evals.py` (new) and `asdlc eval start`, run as `docs/eval-isolation.md` found.

Its first commit is a plan of its own, started with `asdlc plan new measuring-asdlc/06-run-a-case`, read before any code is written. The risk it talks through is a run that is not isolated or not capped.

It is an 8: five requirements, the copy, isolation, grading and a money ceiling, running `claude` on the owner's credentials, and resting on an untried finding. It is not split, because a run that is not isolated or not capped must not exist on `main`.

## Done when

- The task's own `plan.md` is its first commit and was read before any code.
- Each thing the plan's step 6 lists has a test, as its Proof says.
- The total spend cannot pass the ceiling.
- `just check` passes.
