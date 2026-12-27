---
kind: task
step: 3
delivers: [R1, R2]
depends: [02-interrupt-without-orphans]
size: 3
---
# Task: Run eval start inside the signal handling and exit 130

## What to build

Step 3 of `intent/interrupted-eval-run-recorded/plan.md`, in `src/asdlc/cli.py`.

The body of `eval_start` runs inside the signal context manager that task 02 adds to `src/asdlc/io/evals.py`. The interrupt is not caught for good anywhere, so no further run starts.

`main` exits `INTERRUPTED` (130) when the context manager took a signal, however `cli.main` ended: by `Abort`, `KeyboardInterrupt`, `OSError` or `SystemExit`. click writes to stderr before it raises `Abort`, and exits 1 by itself on a broken pipe, so catching `Abort` alone is not enough. Before exiting, flush stdout and stderr, and point each one that cannot be flushed at `/dev/null`, because a flush that fails as Python exits makes the status 120.

The tests go in `tests/test_eval_start.py` and run the command as a process of its own, since `CliRunner` does not go through `main`. Have the stand-in `claude` sleep, give `--runs 2`, and send each signal.

## Done when

- For each of SIGINT, SIGTERM and SIGHUP, a test ends `asdlc eval start` while the stand-in sleeps and finds exit status 130.
- For each of the three, nothing the stand-in started is still running.
- For each of the three, with `--runs 2`, the stand-in started once.
- A test with stderr a pipe whose reader has gone finds exit status 130.
- `just check` exits 0.
