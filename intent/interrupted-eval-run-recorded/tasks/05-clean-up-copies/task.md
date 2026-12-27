---
kind: task
step: 5
delivers: [R5, R6]
depends: [02-interrupt-without-orphans, 03-signals-exit-130, 04-record-interrupted-run]
size: 3
---
# Task: Clean up the copies of an interrupted run

## What to build

Step 5 of `intent/interrupted-eval-run-recorded/plan.md`, in `_replay` in `src/asdlc/cli.py`.

- Make the three folders one at a time inside the `try`, each under the hold that task 02 adds to `src/asdlc/io/evals.py`, together with adding it to what the `finally` removes.
- The `finally` removes them under the hold, so a first signal that arrives during the removal does not stop it.
- With `--keep`, the line that says where the copies are ignores an `OSError`, so that it cannot take the interrupt's place.
- With `--keep`, an interrupted run's output is written to `{ran}.jsonl` as a finished one's is, from the lines task 04 has `_replay` keep, ignoring an `OSError` there too.
- Removing the copies and writing the record do not depend on anything being printed.

The tests go in `tests/test_eval_start.py`. Have the stand-in record the folder it runs in, and interrupt it. Tests run in parallel, so look only for the folders this command made, not for every `/tmp/asdlc-eval-*` folder.

## Done when

- A test interrupts a run without `--keep` and finds none of the command's `/tmp/asdlc-eval-*` folders.
- A test interrupts a run with `--keep` and finds the folders where the warning says, with the run's output in `{ran}.jsonl`.
- The tests look only for folders their own command made.
- `just check` exits 0.
