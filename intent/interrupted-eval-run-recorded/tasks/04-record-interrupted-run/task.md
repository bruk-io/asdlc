---
kind: task
step: 4
delivers: [R3, R4, R7]
depends: [02-interrupt-without-orphans, 03-signals-exit-130]
size: 5
---
# Task: Record a run that was interrupted

## What to build

Step 4 of `intent/interrupted-eval-run-recorded/plan.md`. It is a 5 because the order of appending the line, noting it, printing and removing the copies changes in `_replay` and `eval_start`, and a gap there leaves a run unrecorded or a line written twice.

In `src/asdlc/domain/evals.py`, add a function that takes the case's name, the cost if one is known, the run's limit and the model the output named, and gives an `Outcome` that is `failed`, with `interrupted` as the reason. The cost is the one known, and otherwise the limit, as C1 and C2 of the spec decide. It counts as not passed. Test it in `tests/domain/test_eval_cases.py`.

In `src/asdlc/cli.py`:

- Split what `eval_start` does in `told` in two: appending the run's line to the record, and printing it. The append runs under the hold that task 02 adds to `src/asdlc/io/evals.py`, together with noting that the line is written.
- `_replay` is given the append, and calls it with the outcome it judged, or refused, before it removes any copy. `eval_start` still prints, and still records the `not run` outcomes itself.
- `_replay` keeps the lines `claude` prints through the function it passes to `copies.run` for each line, which still returns `evals.isolation_problem(line)`. It notes that the program is up through the new argument of `run`.
- When `_replay` is interrupted after the program is up and before the line is written, it appends the interrupted outcome, built from `evals.ended(lines)`, and raises again. This covers the run itself and the judging after it. Before the program is up, nothing is appended.

A crash while a run is judged is not part of this (C5). Tests of the command go in `tests/test_eval_start.py`, run as a process of its own as task 03's are.

## Done when

- A test in `tests/domain/test_eval_cases.py` shows the interrupted outcome is `failed` with the reason `interrupted`, at the known cost, and at the limit when no cost is known.
- A run interrupted before the stand-in prints its result has exactly one line in the record, `failed`, `interrupted`, at the run's limit.
- A run interrupted after the stand-in prints its result has exactly one line, at the printed cost.
- A run interrupted during the checks of the run's copy has exactly one line, `failed` with the reason `interrupted`.
- A run interrupted during the checks of the untouched copy has no line.
- The tests that were already in `tests/test_eval_start.py` pass unchanged.
- `just check` exits 0.
