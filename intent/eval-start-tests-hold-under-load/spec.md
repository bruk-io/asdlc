---
kind: spec
---
# Spec: The eval start tests pass on a busy machine

## Requirements

### R1: A failing test of `asdlc eval start` shows everything the command printed, and its traceback if it crashed

This holds for every test in `tests/test_eval_start.py` that fails after running `asdlc eval start` through `start_eval`, the helper the `replay` fixture hands out: the failure output holds the command's stdout, with the reason for each run's verdict, and its stderr. When an exception ended the command, it also holds that exception and its traceback. A test that runs the command as a process of its own is not covered.

### R2: In 20 runs in a row of `just check`, each started with a 1-minute load average of 90 or more, no test fails that passes on the same commit on an idle machine

The 1-minute load average is read just before each run starts and kept with that run's result. What the load does during the run is not judged. 90 is the figure the intent reports. The intent does not say which of the three averages it was or when it was read, so both are this spec's choice. C2 is about the count of 20.

### R3: No check or test is weakened to meet R2

No assertion in `tests/test_eval_start.py` is removed, and none accepts a result it rejected before, to meet R1 or R2. No test in any file is skipped, marked as expected to fail or run again after a failure to meet them. An assertion still changes when a later requirement changes the behaviour it checks.

## Design

**What a failure shows today.** `verdict` in `tests/test_eval_start.py` keeps the first three fields of the line `eval start` prints (case, verdict, cost) and drops the fourth, which says why. So the reason is not shown when the assertion that fails is one on `verdict`: the first one in `test_a_run_that_does_not_fails`, or the only one in `test_the_checks_get_no_variable_the_person_exported`. The second assertion in `test_a_run_that_does_not_fails`, `assert why in done.stdout`, does show the whole line, reason included, when it fails. The intent does not record which assertion failed.

A crash shows less. `CliRunner().invoke` catches an unhandled exception and keeps it in `result.exception`, where a shell would have printed its traceback. For a command that raised before printing anything, stdout and stderr are both empty, and `verdict(done)[1]` then fails with an `IndexError` that does not name the exception.

**Showing it (R1, R3).** `start_eval`, in the `replay` fixture of the same file, prints the result's stdout and stderr before it returns it. When `result.exception` is set and is not a `SystemExit`, it also prints the exception and its traceback, from `result.exc_info`. `CliRunner` sets it to a `SystemExit` for every exit status but 0, which is no crash, and a traceback there would read as one. pytest shows what a test printed only when the test fails, so this covers each test that runs the command through `start_eval` and changes no assertion.

The plan of `interrupted-eval-run-recorded`, in its tasks 03 and 04, adds tests to this file that run the command as a process of its own. Those do not go through `start_eval`, and R1 does not cover them: a failure in one shows what that test's own assertions show.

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

**Decided 2026-12-25 by an agent in the owner's place:** build R1 first and design no fix until a failure shows its reason. Option not taken: fix for load now, by guess, such as by running this file's tests one at a time.

### C2: R2 can be met without the fault being found
- owner: Bruk Habtu

If the failure does not come back, 20 clean runs satisfy R2 with nothing fixed, and they do not prove the suite is steady. 20 is a figure this spec proposes, and neither the intent nor the code gives it. Each run is also made on a machine that has to be loaded on purpose or caught while busy, and is slow there: the one file took 152 seconds in the run under Q1. The proposal is to accept R1 and a record of the runs as the result if nothing fails, and to reopen on the next failure, which will then show its reason.

**Decided 2026-12-25 by an agent in the owner's place:** keep R2 at 20 runs, and if none fails, accept R1 and the record of the runs as the result, knowing they do not prove the suite is steady. Option not taken: hold the intent open until a failure is reproduced and its fault fixed, which may never happen.
