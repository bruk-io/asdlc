---
kind: intent
author: asdlc-loop
---
# Intent: Killing an eval run can leave the commands it started running

## Problem

`claude` starts a tool's command in a process group of its own. When `claude`'s process group is killed, a command that was running is left running.

What was seen, on 2026-12-25 with Claude Code 2.1.358 on macOS: a model was asked to run `sleep 97` in the foreground. `claude` had process group 50409, and the shell and the `sleep` under it had process group 50518. Three seconds after SIGKILL to `claude`'s group, the `sleep` was still running. `docs/eval-isolation.md` records the trial.

By reading the code only: an eval run is stopped by killing the process group of the program it started, so what `claude`'s tools are running at that moment is left behind. This was not tried through `asdlc eval start`.

The spec of `interrupted-eval-run-recorded` reaches only the process groups `eval start` starts (R1, C4), so building it does not change this.

## Proposed outcome

- After an eval run is stopped, no command that the run's `claude` started is still running.

## Affected users and systems

People who run evals. A command left behind goes on running on their machine after the run is over.

## Constraints

- A run that ends by itself is recorded as it is today.
- Stopping a run does not end a program that the run did not start.

## Open questions

### Q1: Which ways of stopping a run leave commands behind: an interrupt, the time limit, a refused line, the budget limit?

### Q2: Is the same seen on Linux, and with a command that `claude` runs in the background?

### Q3: Can a command left behind still cost money or change anything outside the run's copy, and for how long does it go on?
