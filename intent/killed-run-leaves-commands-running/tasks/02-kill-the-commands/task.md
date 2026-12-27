---
kind: task
step: 2
delivers: [R1, R2, R3, R4]
depends: [01-try-the-design-on-claude]
size: 5
---
# Task: Find and kill the commands of a run that is stopped

## What to build

Step 2 of the plan, which delivers R1 to R4 of the spec. It is a 5 because it has several moving parts: a new decision in `domain`, a signal and listing loop in `io` that has to be safe under interrupts, the hand-over in `cli.py`, and tests at three levels with real processes. Read the record the task `01-try-the-design-on-claude` left in `docs/eval-isolation.md` first: if the foreground command was not a descendant of `claude`, do not build this.

A command of the run's is a process that, when the run is stopped, is in `claude`'s process group or descends from `claude`. Nothing is matched by name, folder or user (R4). A command whose parent has already ended is not found, which the spec accepts (C1).

In `src/asdlc/domain/evals.py`, add `descendants(listing: str, pid: int) -> tuple[int, ...]`. It takes what `ps -A -o pid=,ppid=` printed and gives every process that descends from `pid`, each parent before its children, without `pid` itself. A line it cannot read is passed over.

In `src/asdlc/io/evals.py`:

- `run` takes a new keyword, `descendants`, a function of that shape, which does nothing when it is not given. `io` imports nothing from `domain`, so it is handed in as `refused` is.
- Both of `run`'s calls of `_end` use it. Only while `started.returncode` is `None`, so that the pid is still `claude`'s: under `held()`, send `claude` SIGSTOP; list the processes; send SIGSTOP to each descendant not tried yet, parents first; list again until a listing shows no new one; send SIGKILL to each descendant; then kill `claude`'s group and wait, as `_end` does today.
- A process that has gone, or may not be signalled, is passed over and counts as tried, so the loop ends.
- `ps` is started in a session of its own, so that a second Ctrl-C at the terminal does not kill it, and with a time limit. When it cannot be started, fails or runs over, `claude`'s group is killed as today.
- `_ran_git` keeps calling `_end` as it does now. `test_a_first_signal_as_a_program_is_ended_leaves_nothing` in `tests/io/test_eval_runs.py` replaces `_end` with a function of one argument, so change it if `_end`'s signature changes.

In `src/asdlc/cli.py`, `_replay` hands `evals.descendants` to the one `copies.run` that starts `claude`. `_run_check` and `present` hand nothing.

Tests:

- `tests/domain/test_evals.py`: a tree of several levels, a process outside it, the order, a pid with no children, and a line that cannot be read.
- `tests/io/test_eval_runs.py`, which may not import `domain`, so it hands `run` a small function of its own. The stand-in starts a child that moves to a group of its own and then writes its pid, so that a test cannot pass with the child still in the stand-in's group. For an interrupt, the time limit and a refused line, the child is gone afterwards. A process the test started itself is still running. With no `ps` on `PATH`, the program's group is still killed.
- `tests/test_eval_start.py`, which runs the whole command: a stand-in `claude` with such a child. SIGINT, SIGTERM and SIGHUP each leave neither running, and so does a line that shows the run is not isolated. The time limit is `_RUN_SECONDS` in `cli.py`: the test for it sets it low on a run in the test's own process.

## Done when

- After `asdlc eval start` is ended by SIGINT, SIGTERM or SIGHUP, the stand-in's child in a group of its own is no longer running (R1).
- After a run is stopped at its time limit, that child is no longer running (R2).
- After a run is stopped for a line it printed, that child is no longer running (R3).
- A process the test started itself is still running after each way of stopping (R4).
- With no `ps` on `PATH`, the program's group is still killed.
- A run that ends by itself is recorded as it was before.
- `descendants` has the tests named above, and `tests/test_layers.py` passes.
- `just check` passes.
