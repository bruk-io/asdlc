---
kind: plan
---
# Plan: Killing an eval run can leave the commands it started running

## Files that change

- docs/eval-isolation.md
- src/asdlc/domain/evals.py
- src/asdlc/io/evals.py
- src/asdlc/cli.py
- tests/domain/test_evals.py
- tests/io/test_eval_runs.py
- tests/test_eval_start.py
- README.md

## Order of work

### Step 1: Try the design on a real claude

Groundwork: step 2 rests on what this shows. It spends money, so whoever runs it needs a person's leave to. `just check` does not run it.

Run the command of `docs/eval-isolation.md`, changed as in its "Process groups of the tools' commands" trial (an empty folder directly under `/tmp`, a session of its own, `--model haiku`, `--tools Bash`, `--allowedTools 'Bash(sleep:*)'`, no `--plugin-dir`, `--max-budget-usd 0.25`). Spend no more than $1 in all. Stop `claude` with SIGSTOP, list the processes with `ps -A -o pid=,ppid=,pgid=`, and end by hand what is left after each trial.

1. A `sleep` in the foreground: is it still a descendant of `claude` once `claude` is stopped?
2. A command that `claude` runs in the background: the same question (C3).
3. A run that reaches its budget limit, and a run that ends by itself with a command still in the background: is a command left running after `claude` has exited (C2)? If one is, capture it as an intent of its own, on its own branch.

Record each result in `docs/eval-isolation.md`, with the version of `claude`, the system and what the trials cost. A trial that could not be made within the limit is recorded as not tried.

If the foreground command is not a descendant of `claude`, stop: the design does not work, and the spec has to be revised before step 2. If only the background command is not, and it is not in `claude`'s group, it is outside what R1 to R3 cover (C1), and step 3 says so.

### Step 2: Find and kill the commands of a run that is stopped
- delivers: R1, R2, R3, R4

In `src/asdlc/domain/evals.py`, add `descendants(listing: str, pid: int) -> tuple[int, ...]`. It takes what `ps -A -o pid=,ppid=` printed and gives every process that descends from `pid`, each parent before its children, without `pid` itself. A line it cannot read is passed over.

In `src/asdlc/io/evals.py`:

- `run` takes a new keyword, `descendants`, a function of that shape, which does nothing when it is not given. `io` imports nothing from `domain`, so it is handed in as `refused` is.
- Both of `run`'s calls of `_end` use it. Only while `started.returncode` is `None`, so that the pid is still `claude`'s: under `held()`, send `claude` SIGSTOP; list the processes; send SIGSTOP to each descendant not tried yet, parents first; list again until a listing shows no new one; send SIGKILL to each descendant; then kill `claude`'s group and wait, as `_end` does today.
- A process that has gone, or may not be signalled, is passed over and counts as tried, so the loop ends.
- `ps` is started in a session of its own, so that a second Ctrl-C at the terminal does not kill it, and with a time limit. When it cannot be started, fails or runs over, `claude`'s group is killed as today.
- `_ran_git` keeps calling `_end` as it does now. `test_a_first_signal_as_a_program_is_ended_leaves_nothing` replaces `_end` with a function of one argument, so change it if `_end`'s signature changes.

In `src/asdlc/cli.py`, `_replay` hands `evals.descendants` to the one `copies.run` that starts `claude`. `_run_check` and `present` hand nothing.

Tests:

- `tests/domain/test_evals.py`: a tree of several levels, a process outside it, the order, a pid with no children, and a line that cannot be read.
- `tests/io/test_eval_runs.py`, which may not import `domain`, so it hands `run` a small function of its own. The stand-in starts a child that moves to a group of its own and then writes its pid, so that a test cannot pass with the child still in the stand-in's group. For an interrupt, the time limit and a refused line, the child is gone afterwards. A process the test started itself is still running. With no `ps` on `PATH`, the program's group is still killed.
- `tests/test_eval_start.py`, which runs the whole command: a stand-in `claude` with such a child. SIGINT, SIGTERM and SIGHUP each leave neither running, and so does a line that shows the run is not isolated. The time limit is `_RUN_SECONDS` in `cli.py`: the test for it sets it low on a run in the test's own process.

### Step 3: Say what a stopped run can still leave

In `README.md`, beside what it says of `asdlc eval start`: stopping a run also ends the commands its `claude` started, except one whose parent had already ended (C1); where `ps` cannot list processes only `claude`'s group is killed; and Linux was not tried (C3), unless step 1 or a later trial did. Say what step 1 found of the budget limit and of a command in the background. A SIGKILL of `asdlc eval start`, or a loss of power, still leaves everything running.

## Risks

- Step 1 is the riskiest: the design has not been tried. If `claude` detaches a command so that it no longer descends from it, step 2 cannot meet R1 to R3 and the spec has to change.
- A command whose parent has ended is not found (C1).
- What `claude` leaves at its budget limit is not known (C2), and only one system and one version of `claude` were seen (C3). What a command left behind can cost or change is not known (C4).
- A pid can end and be used again between a listing and its signal, which would end a program the run did not start (R4). Stopping parents before their children keeps that window small, and does not close it.
- `asdlc` itself killed half way leaves processes stopped rather than running.
- A command that `ps` shows but that may not be signalled, such as one run through `sudo`, is left running.

## Proof

- R1: the signal tests in `tests/test_eval_start.py` and `tests/io/test_eval_runs.py`, where the child in a group of its own is gone after SIGINT, SIGTERM and SIGHUP.
- R2: the time limit tests in the same two files.
- R3: the refused line tests in the same two files.
- R4: the test in `tests/io/test_eval_runs.py` where a process the test started is still running after each way of stopping, and the tests of `descendants` in `tests/domain/test_evals.py`, which give nothing outside the tree.
- That a real `claude`'s commands are descendants of it, which no stand-in can show: the record of step 1 in `docs/eval-isolation.md`.
- `just check` passes.
