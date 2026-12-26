---
kind: plan
---
# Plan: The eval start tests pass on a busy machine

## Files that change

- tests/test_eval_start.py
- docs/eval-start-under-load.md (new)

## Order of work

### Step 1: Show what `eval start` printed when a test of it fails
- delivers: R1, R3

All in `tests/test_eval_start.py`. Nothing under `src/` changes, and no assertion that is there changes.

In the `replay` fixture, `start_eval` keeps the result of `CliRunner().invoke` and, before it returns it:

- prints `result.stdout` and `result.stderr`;
- when `result.exception` is set and is not a `SystemExit`, also prints the exception and its traceback from `result.exc_info`, with `traceback.print_exception`. A `SystemExit` is what `CliRunner` keeps for every exit status but 0, so it is not a crash.

Print to stdout. pytest shows what a test printed only when the test fails.

Add two tests to the same file, which call `start_eval` and then read what it printed with `capsys.readouterr()`:

- a run that fails, such as `made("true")`: the output holds `result.stdout`, with the reason `exited 1`, and `result.stderr`, and no `Traceback`;
- a command that crashes: `monkeypatch` `asdlc.cli._replay` to raise a `RuntimeError` with a message of its own. The output holds `Traceback`, `RuntimeError` and that message.

### Step 2: Run `just check` 20 times on a loaded machine and keep the record
- delivers: R2, R3

This needs step 1 merged, so that a failure of a test that uses `start_eval` shows its reason. It is work on one machine over time, and its result is `docs/eval-start-under-load.md`. It runs no model: the tests use a stand-in `claude`.

In a clone of the repository, on one commit of `main` that holds step 1, make 20 runs of `just check` one after another. Before each one, read the 1-minute load average with `uptime`, the first of its three figures, and start the run only when it is 90 or more. Load the machine on purpose, for example with enough `yes > /dev/null` processes to hold it there, and stop them afterwards, or run while it is busy with other work.

The record gives the date, the machine, the commit, how the load was made, and one line for each run: its number, the load read just before it, its exit status and each test that failed. Keep the full output of each failed run until its reason is in the record.

For each test that failed, run it on the same commit on the idle machine. When it fails there too, it does not count against R2, and the record says so. When it passes there, the record holds what the failure showed, and the runs do not meet R2. The fix is not planned here: C1 holds that none is designed until a failure shows its reason. Revise this plan with the fix and the files it changes, build it, and make 20 runs again on a commit that holds it.

When no run has such a failure, the record says that this does not prove the suite is steady (C2). The fix, if there is one, is held to R3 as well.

## Risks

- Step 2 is the riskiest. It can be slow, since the one file took 152 seconds on a loaded machine in the spec's run, and the load can drop between runs, so each run waits for it.
- C1: the cause may not be load. Then the 20 runs can pass with the fault still there, or fail for a reason that no change for load would fix.
- C2: R2 can be met with nothing fixed.
- A failure in a test that does not use `start_eval`, in this file or another, shows only what that test's own assertions show, so its reason may take more work to get.
- `intent/interrupted-eval-run-recorded/plan.md` also adds tests to `tests/test_eval_start.py`. A change built at the same time can conflict in text. Its tests run the command as a process of its own, which R1 does not cover.
- Loading the machine on purpose slows everything else on it, including other sessions' test runs.

## Proof

- R1: the two tests of step 1 in `tests/test_eval_start.py`: one for a run that fails, which shows stdout with the reason and stderr, and one for a crash, which also shows the exception and its traceback.
- R2: `docs/eval-start-under-load.md` lists 20 runs in a row on one commit, each with a load of 90 or more read before it, and no failed test that passes on that commit on the idle machine.
- R3: a person reads the diff of `tests/` in each pull request of this intent: no assertion in `tests/test_eval_start.py` is removed or accepts more, and no test in any file is skipped, marked as expected to fail or run again after a failure. `just check` exits 0.
