---
kind: task
step: 1
delivers: []
size: 3
---
# Task: Try on a real claude that its commands can be found

## What to build

Step 1 of the plan: groundwork that tries the design in the spec on a real `claude`, before any code. `asdlc eval start` kills only the process group of the `claude` it started (`_end` in `src/asdlc/io/evals.py`), and `claude` starts a tool's command in a group of its own, so a running command is left behind. The design finds those commands as the descendants of `claude`'s pid. It has not been tried. The only file that changes is `docs/eval-isolation.md`, unless a command is found left behind in the third trial below.

The trials spend money, so whoever runs them needs a person's leave first. `just check` does not run them.

Run the command of `docs/eval-isolation.md`, changed as in its "Process groups of the tools' commands" trial: an empty folder directly under `/tmp`, a session of its own, `--model haiku`, `--tools Bash`, `--allowedTools 'Bash(sleep:*)'`, no `--plugin-dir`, `--max-budget-usd 0.25`. Spend no more than $1 in all. Stop `claude` with SIGSTOP, list the processes with `ps -A -o pid=,ppid=,pgid=`, and end by hand what is left after each trial.

1. A `sleep` in the foreground: is it still a descendant of `claude` once `claude` is stopped?
2. A command that `claude` runs in the background: the same question (C3 in the spec).
3. A run that reaches its budget limit, and a run that ends by itself with a command still in the background: is a command left running after `claude` has exited (C2)? If one is, capture it as an intent of its own, on its own branch.

Record each result in `docs/eval-isolation.md`, with the version of `claude`, the system and what the trials cost. A trial that could not be made within the limit is recorded as not tried.

If the foreground command is not a descendant of `claude`, stop: the design does not work, and the spec has to be revised before the task `02-kill-the-commands` is built. If only the background command is not, and it is not in `claude`'s group, it is outside what R1 to R3 cover (C1), and the task `03-say-what-is-left` says so.

## Done when

- A person gave leave to spend before any trial was run.
- `docs/eval-isolation.md` gives a result, or "not tried", for each of: the foreground command, the background command, the run that reaches its budget limit and the run that ends by itself with a command in the background.
- It gives the version of `claude`, the system and what the trials cost, which is no more than $1.
- If a command was left running after `claude` exited, an intent for it is on its own branch.
- If the foreground command was not a descendant of `claude`, the record says the spec has to be revised before step 2 of the plan.
