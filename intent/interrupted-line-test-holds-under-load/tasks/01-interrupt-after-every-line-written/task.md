---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 2
---
# Task: Raise the interrupt in the hand-over test only once the program has written every line

## What to build

Step 1 of `intent/interrupted-line-test-holds-under-load/plan.md`. In `tests/io/test_eval_runs.py`, change `test_an_interrupted_run_hands_over_each_line_not_yet_handed_over` and nothing else.

The test can fail on a busy machine with `['a']` where it expects `['a', 'b', 'c']`. Its `printf` may write the lines in more than one write, so the signal can be raised, and the program killed, before `b` and `c` are written.

- The script becomes `printf 'a\nb\nc'; touch written; sleep 60`. `evals.run` starts it with the `copy` fixture's folder as its working folder, so the marker is `copy / "written"`.
- In `refused`, on the line `a` and before `signal.raise_signal(signal.SIGTERM)`, wait for `copy / "written"` to exist, looking again after a short `time.sleep`, with a deadline of 20 seconds by `time.monotonic`. When the deadline passes without the marker, fail the test with `pytest.fail` and a message that says the program did not finish writing. 20 seconds is inside the limit of 30 the test gives `evals.run`.
- Remove the comment "One write, so all three are there when the first is handed over." A comment in its place says that the interrupt waits for the marker because `printf` may write the lines in more than one write.
- `assert handed == ["a", "b", "c"]` stays as it is.

`src/asdlc/io/evals.py` does not change: when `run` is interrupted it ends the program, then hands `refused` every line of the output file past those it had counted. No check or test is weakened: add no retry, skip or looser assertion.

`refused` is called inside `evals.held()`, so while it waits for the marker a signal from outside is held until the wait ends, for 20 seconds at most.

### Temporary proof runs

Make each edit below only to run `uv run pytest tests/io/test_eval_runs.py -k hands_over`, and undo it before committing. The pull request says what each run gave.

- R1: with the script `printf 'a\n'; sleep 5; printf 'b\n'; sleep 5; printf 'c'; touch written; sleep 60`, the test passes. This also covers lines that had not been read, and an unfinished last line.
- R2, lines that had been read: pass `up=lambda: time.sleep(1)` to `evals.run`, so the script has written all three before the first read. The test passes.
- R3: with the `for line in _printed(out.fileno())[len(lines) :]:` loop taken out of `run` in `src/asdlc/io/evals.py`, the test fails with `handed` equal to `['a']`, both with the committed script and with the R1 script.

## Done when

- The test's script makes `copy / "written"` after its `printf`, and `refused` waits for that file before it raises the signal.
- The wait has a deadline of 20 seconds, and the test fails with a message when the deadline passes without the marker.
- The "One write" comment is gone and the comment in its place gives the reason for the wait.
- The assertion is still `handed == ["a", "b", "c"]`.
- The committed change touches only that test in `tests/io/test_eval_runs.py`, apart from the task's own documents.
- The pull request says what the R1, R2 and R3 runs gave: R1 and R2 passed, and R3 failed with `['a']` with both scripts.
- `just check` exits 0.
