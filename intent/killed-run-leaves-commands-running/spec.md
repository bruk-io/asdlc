---
kind: spec
---
# Spec: Killing an eval run can leave the commands it started running

## Requirements

In these, a command of the run's is a process that, when the run is stopped, is in `claude`'s process group or descends from `claude`. R1 to R3 hold where `ps` can list processes. C1 says what they leave out.

### R1: After `asdlc eval start` is ended by SIGINT, SIGTERM or SIGHUP, no command of the run's is still running

### R2: After a run is stopped for running past its time limit, no command of the run's is still running

### R3: After a run is stopped for a line it printed, no command of the run's is still running

Today that is a line that shows the run is not isolated.

### R4: Stopping a run ends no program that the run did not start

## Design

Today `run` in `src/asdlc/io/evals.py` starts `claude` in a session of its own, and `_end` kills its process group. An interrupt, the time limit and a refused line all stop `claude` through `_end`. `claude` starts a tool's command in a group of its own (`docs/eval-isolation.md`), so that kill does not reach it.

**Finding the commands (R1, R2, R3).** A process group does not say which commands are `claude`'s, but each process names its parent. So the commands are found while `claude` is still alive, as the descendants of its pid:

1. Stop `claude` with SIGSTOP, so it starts nothing more.
2. List every process with its parent, with `ps -A -o pid=,ppid=`.
3. Stop each descendant not stopped yet, and list again until a listing shows no new one.
4. Kill the descendants and `claude`'s group.

A process that has not ended is stopped and never continued, so it cannot outlive the kill by starting another. When the listing cannot be had, `claude`'s group is killed as it is today.

Which pids descend from one is a decision, so it is a new function in `src/asdlc/domain/evals.py` that takes the listing as data. `src/asdlc/cli.py` hands it to `run`, as it hands over `refused`, because `io` imports nothing from `domain`. The listing and the signals are in `src/asdlc/io/evals.py`. The whole of it runs under `held`, so a signal cannot stop it half way. Only the run of `claude` is given the function.

This has not been tried. The plan tries it first on a real `claude`: that the command of the trial in `docs/eval-isolation.md` is still a descendant of `claude` when it is stopped, and the same for a command run in the background. A trial costs money and has a limit, as the earlier ones did.

**Only the run's own (R4).** A process is ended when it is in `claude`'s group or descends from `claude`. Nothing is matched by name, by folder or by user.

**A run that ends by itself.** `claude` has exited by the time `_end` is reached, so it has no descendants to find, and the record is written as it is today.

**Tests and documents.** `tests/domain/test_evals.py` checks which pids the new function gives. `tests/io/test_eval_runs.py` checks, with a stand-in that starts a child in a group of its own, that each of the three ways of stopping leaves nothing running and that an unrelated program is left alone. `README.md` says which commands a stopped run can still leave (C1), and `docs/eval-isolation.md` records what the plan's trial finds.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A run that ends by itself is recorded as it is today. | `interrupted-eval-run-recorded.R7`, which stays in force. The design changes nothing in what is recorded. |
| Stopping a run does not end a program that the run did not start. | R4 |

## Open questions from intent

### Q1: Which ways of stopping a run leave commands behind: an interrupt, the time limit, a refused line, the budget limit?
- answer: carried

From reading the code, not tried: an interrupt, the time limit and a refused line all kill `claude`'s group and nothing else, so each can leave a command behind. R1, R2 and R3 cover them. At the budget limit `claude` ends itself, and what it leaves then is not known. That part is carried to C2, where it is decided.

### Q2: Is the same seen on Linux, and with a command that `claude` runs in the background?
- answer: carried

Neither was tried. Carried to C3, where it is decided.

### Q3: Can a command left behind still cost money or change anything outside the run's copy, and for how long does it go on?
- answer: carried

Carried to C4, where it is decided.

## Areas of concern

### C1: A command whose parent has ended is not found, so R1, R2 and R3 cannot be promised for it
- owner: asdlc-loop

The intent's outcome is that no command the run's `claude` started is still running, and its constraint is that stopping a run ends nothing the run did not start. The design follows parents. A command put in the background whose parent has since ended no longer descends from `claude`, so the design misses it, and R1 to R3 are not met for it. Finding it another way, such as by its name or the folder it runs in, can end a program the run did not start.

**Decided 2026-12-25 by an agent in the owner's place:** keep the constraint whole, accept that such a command is left, narrow R1 to R3 to the commands still under `claude`, and say so in `README.md`.

Reason: ending a program the run did not start is worse than leaving one it did, and R1 to R3 then promise only what the design can do.

Not taken: finding such a command by its name or the folder it runs in.

### C2: A run that stops at its budget limit may leave commands behind
- owner: asdlc-loop

`claude` ends itself there, so no requirement covers it and the design finds nothing afterwards. The same holds for a run that ends by itself with a command still in the background. Whether `claude` leaves commands in either case is not known. The intent's outcome speaks of a run that is stopped, and does not say whether this is one.

**Decided 2026-12-25 by an agent in the owner's place:** the plan tries it, and if commands are left, they are captured as an intent of their own.

Reason: whether any are left is not known.

Not taken: adding a requirement about the budget limit or a run that ends by itself before that is known.

### C3: The design rests on behaviour seen on one system, and for one kind of command
- owner: asdlc-loop

The one trial was on macOS with Claude Code 2.1.358, with a command in the foreground. On Linux, with a command in the background, or with a later `claude`, the processes may be arranged differently. `ps` may also be absent from a small Linux image, where only `claude`'s group would be killed.

**Decided 2026-12-25 by an agent in the owner's place:** the plan tries the background case, and `README.md` says Linux was not tried unless it is.

Reason: the background case can be tried where the first trial was run.

Not taken: holding the work until it is tried on Linux.

### C4: What a command left behind can cost or change is not known
- owner: asdlc-loop

An eval run is not a sandbox: `docs/eval-isolation.md` says an allowed interpreter or build tool can use the person's logins. So a command left behind could change things outside the run's copy, as it could during the run. Which commands can be left depends on what a case allows, and how long one goes on was not measured. A SIGKILL of `asdlc eval start`, or a loss of power, still leaves everything running, which `interrupted-eval-run-recorded` accepted (its C3).

**Decided 2026-12-25 by an agent in the owner's place:** accept this once R1 to R3 hold, and set no time limit of its own on what is left.

Reason: a limit would need the commands to be found, which is what cannot be done for these.

Not taken: a watcher that ends what is left after a time.
