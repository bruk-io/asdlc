---
kind: task
step: 2
delivers: []
size: 5
---
# Task: Let a program be interrupted without being left running

## What to build

Step 2 of `intent/interrupted-eval-run-recorded/plan.md`. All the code is in `src/asdlc/io/evals.py`. It is a 5 because a signal can arrive between any two lines, and the context managers, `run` and both git starts have to leave no gap.

- Add a context manager for the signals. Inside it the first SIGINT, SIGTERM or SIGHUP raises `KeyboardInterrupt`, and later ones are ignored. A signal that was ignored on entry stays ignored, so a run under `nohup` still outlives its terminal. It notes that it took a signal, in something `src/asdlc/cli.py` can read after the block has ended, and puts the old handlers back on exit.
- Add a second context manager that holds a signal for the length of its block and acts on it at the end. Outside the first one it does nothing.
- `run` starts the program under the hold, so the signal is not acted on until the program is inside the `try` whose `finally` calls `_end`. It takes a new argument, a function it calls once the program is up and inside that `try`. It is not called when the program could not be started.
- When `run` is interrupted it calls `_end`, then reads what is left in the output file and gives each line not yet handed over to `refused`, then raises again. What `refused` returns then is ignored.
- `_git` and `file_bytes` start git as `run` starts a program: in a session of its own, held until it is inside a `try`, with `_end` in the `finally`. `_git` still passes `stdin` and returns text, and `file_bytes` still returns bytes. `_git` is under every step that makes a copy, so a mistake there breaks every run.

`intent/eval-ignores-inherited-git-dir/spec.md` also changes `_git` and `file_bytes`, to give git an environment. Keep whatever environment they pass by the time this is built.

The tests go in `tests/io/test_eval_runs.py`. Set the handlers each test starts from, since a runner can start pytest with a signal ignored. Put each signal where the test controls it, not at an arbitrary moment.

## Done when

- For each of SIGINT, SIGTERM and SIGHUP, a test sends it to its own process while a program that has started a child is running under the context manager, and checks that neither is left.
- The same is tested for git, with a stand-in `git` first on `PATH`, through both `_git` and `file_bytes`.
- A test shows that a signal ignored on entry stays ignored.
- A test shows that a second signal does not stop the clean-up of the first.
- A test shows that a held signal is acted on at the end of the block and not before.
- A test shows that an interrupted `run` hands `refused` each line not yet handed over before it raises.
- `run` calls its new function only when the program was started, and a test shows both cases.
- `just check` exits 0.
