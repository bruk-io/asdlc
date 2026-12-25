---
kind: spec
---
# Spec: The eval start tests pass on a busy machine

## Requirements

### R1: A failing test of `asdlc eval start` shows everything the command printed

This holds for every test in `tests/test_eval_start.py` that fails after running `asdlc eval start`: the failure output holds the command's stdout, with the reason for each run's verdict, and its stderr.

### R2: In 20 runs in a row of `just check` at a load average of 90 or more, no test fails that passes on the same commit on an idle machine

The load figure is the one the intent reports. C2 is about the count of 20.

### R3: Every assertion in `tests/test_eval_start.py` today is still made, on every run of the suite

No test is skipped, marked as expected to fail or run again after a failure, and no assertion accepts a result it rejects today.

## Design

**What a failure shows today.** `verdict` in `tests/test_eval_start.py` keeps the first three fields of the line `eval start` prints (case, verdict, cost) and drops the fourth, which says why. The two tests the intent names assert on the verdict, so their failure shows that a run was not judged as expected and not the reason.

**Showing it (R1, R3).** `start_eval`, in the `replay` fixture of the same file, prints the result's stdout and stderr before it returns it. pytest shows what a test printed only when the test fails, so this covers each test that uses it and changes no assertion.

**Finding the cause, then fixing it (R2).** With R1 in place, run `just check` repeatedly on a loaded machine and read the reason from a failure. The fix goes where that reason points, in the code `eval start` runs or in how the tests are run. No fix is designed here, because no cause is known (C1).

What reading the code on `main` shows:

- A run's program is stopped after `_RUN_SECONDS` (3600) and each check after `_CHECK_SECONDS` (1800), both in `src/asdlc/cli.py`. A load would have to stretch a one-line shell script that far for either to be the cause.
- In `src/asdlc/io/evals.py`, `make_copy` does not look at whether `git add` worked, and `ignored` reads a failed `git check-ignore` as nothing being ignored. These are places where a git command that fails would not be reported as such. Neither is shown to have caused the failures.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| No check or test is weakened. | R3, and the design adds output to a failure without changing what is asserted |

## Open questions from intent

### Q1: Is load the cause?
- answer: carried

Neither the intent nor the code says. The intent has two failures at a load average of about 90 and one pass on a rerun, and calls the cause not confirmed. One run of the file while this spec was written, on 2026-12-25 with the 1 and 5 minute load averages between about 67 and 97, passed 21 of 21 in 152 seconds, so a high load does not make them fail every time. Carried to C1.

## Areas of concern

### C1: Load may not be the cause, or may not be the whole of it
- owner: Bruk Habtu

The failures were seen once, and the reason each run gave was not kept. A change built on the guess that load is the cause could leave the real fault in place. The proposal is to build R1 first and to decide the fix from a failure that shows its reason.

### C2: R2 can be met without the fault being found
- owner: Bruk Habtu

If the failure does not come back, 20 clean runs satisfy R2 with nothing fixed, and they do not prove the suite is steady. 20 is a figure this spec proposes, and neither the intent nor the code gives it. Each run is also made on a machine that has to be loaded on purpose or caught while busy, and is slow there: the one file took 152 seconds in the run under Q1. The proposal is to accept R1 and a record of the runs as the result if nothing fails, and to reopen on the next failure, which will then show its reason.
