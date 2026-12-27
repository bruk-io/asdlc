---
kind: task
step: 3
delivers: [R3, R4, R5]
size: 3
---
# Task: Run every check untouched and refuse one that does not finish

## What to build

Step 3 of the plan: on the untouched copy, every check is run, and a case with one that does not finish within the time limit for a check is refused before any model runs.

In `_replay` in `src/asdlc/cli.py`, replace the call of `_failing` on the untouched copy with one that runs every line of `case.checks` with `copies.run` and `_CHECK_SECONDS`, and keeps for each the line, the exit status, why it was stopped and the end of its output. `_failing` stays for the copy the model ran in, where checks still run up to the first failure.

Add to `src/asdlc/domain/evals.py` a function that takes those results and gives the reason for refusal, or nothing: first, a check that was stopped or could not be started (`copies.run` says why), named in the reason; otherwise, when every check exited 0, "the checks already pass on the untouched copy", as today (`measuring-asdlc.R18`). Any other exit status, 127 included, is not a reason, so that a check that calls a script the run is meant to create is still run.

In `README.md`, in the paragraph that begins "`asdlc eval start` costs money", say that a check that does not finish untouched refuses the case, and that a check can bound itself in its own line, such as with `timeout` where the machine has it (C3 in the spec).

The `replay` fixture in `tests/test_eval_start.py` has a `made` that writes one check. Give it a way to write more.

## Done when

- A case whose first check fails and whose second outlasts a `_CHECK_SECONDS` made small with `monkeypatch` gives `refused` with no run and the second check in the reason: a test in `tests/test_eval_start.py` shows it.
- A case whose check invokes `./made.sh`, which the stand-in `claude` creates, is run and passes, in a test in the same file.
- `tests/domain/test_evals.py` covers a stopped check after a failing one, a check that could not start, all checks passing, and a status of 127 that is run.
- Checks on the copy the model ran in still stop at the first failure, and `test_a_run_that_does_not_fails` still passes.
- `README.md` says what this task's "What to build" lists.
- `just check` exits 0.
