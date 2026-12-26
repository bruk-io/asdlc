---
kind: task
step: 3
delivers: []
depends: [01-try-the-design-on-claude, 02-kill-the-commands]
size: 1
---
# Task: Say what a stopped run can still leave

## What to build

Step 3 of the plan. In `README.md`, beside what it says of `asdlc eval start`, say what a stopped run can still leave running:

- Stopping a run also ends the commands its `claude` started, except one whose parent had already ended (C1 in the spec).
- Where `ps` cannot list processes, only `claude`'s group is killed.
- Linux was not tried (C3), unless the trials of the task `01-try-the-design-on-claude`, or a later one, tried it.
- What those trials found of the budget limit and of a command in the background, as recorded in `docs/eval-isolation.md`. If the background command was neither a descendant of `claude` nor in its group, say that it is left running.
- A SIGKILL of `asdlc eval start`, or a loss of power, still leaves everything running.

Check the wording against what the task `02-kill-the-commands` built.

## Done when

- `README.md` says each of the five things listed above, next to what it says of `asdlc eval start`.
- What it says of the budget limit and of a background command matches the record in `docs/eval-isolation.md`, including "not tried" where that is the record.
- `just check` passes.
