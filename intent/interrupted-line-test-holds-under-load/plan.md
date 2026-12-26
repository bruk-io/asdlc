---
kind: plan
---
# Plan: The test of lines handed over after an interrupt passes on a busy machine

## Files that change

- tests/io/test_eval_runs.py

## Order of work

### Step 1: Raise the interrupt only once the program has written every line
- delivers: R1, R2, R3

In `tests/io/test_eval_runs.py`, change `test_an_interrupted_run_hands_over_each_line_not_yet_handed_over` and nothing else.

- The script becomes `printf 'a\nb\nc'; touch written; sleep 60`. `evals.run` starts it with `copy` as its folder, so the marker is `copy / "written"`.
- In `refused`, on the line `a` and before `signal.raise_signal(signal.SIGTERM)`, wait for `copy / "written"` to exist, looking again after a short `time.sleep`, with a deadline of 20 seconds by `time.monotonic`. When the deadline passes without the marker, fail the test with `pytest.fail` and a message that says the program did not finish writing. 20 seconds is inside the limit of 30 the test gives `evals.run`.
- Remove the comment "One write, so all three are there when the first is handed over." A comment in its place says that the interrupt waits for the marker because `printf` may write the lines in more than one write.
- `assert handed == ["a", "b", "c"]` stays as it is.

`src/asdlc/io/evals.py` does not change: when `run` is interrupted it ends the program, then hands `refused` every line of the output file past those it had counted.

## Risks

- This has one step, and its risk is that the test passes without checking the hand-over. The R3 proof below is the guard against that.
- `refused` is called inside `evals.held()`, so while it waits for the marker a signal from outside is held until the wait ends, for 20 seconds at most.
- The failure of 2026-12-25 was not reproduced under load. The spec produced the same result, `['a']`, by delaying the writes, so the R1 proof delays the writes too.
- The spec has no areas of concern.

## Proof

Each edit below is temporary, is made to run `uv run pytest tests/io/test_eval_runs.py -k hands_over`, and is undone before committing. The pull request says what each run gave.

- **R1:** with the script `printf 'a\n'; sleep 5; printf 'b\n'; sleep 5; printf 'c'; touch written; sleep 60`, the test passes.
- **R2:** the R1 run covers lines that had not been read, since `b` and `c` are written after `a` is handed over, and `c` is an unfinished last line. For lines that had been read, pass `up=lambda: time.sleep(1)` to `evals.run`, so the script has written all three before the first read, and the test passes.
- **R3:** with the `for line in _printed(out.fileno())[len(lines) :]:` loop taken out of `run` in `src/asdlc/io/evals.py`, the test fails with `handed` equal to `['a']`, both with the committed script and with the R1 script.

With every temporary edit undone, `just check` exits 0.
