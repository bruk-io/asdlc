---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Find out whether claude puts its tools' commands in process groups of their own

## What to build

Step 1 of `intent/interrupted-eval-run-recorded/plan.md`, asked for by C4 of its spec: find out whether `claude` puts its tools' commands in process groups of their own. No code changes.

Run the command `docs/eval-isolation.md` records, in an empty folder made directly under `/tmp`, from a session of its own (`start_new_session=True`), with a prompt that has the Bash tool run a long `sleep`. While it runs, read the process group of `claude` and of the `sleep` with `ps -o pid,ppid,pgid,command`. Then kill `claude`'s group with SIGKILL and look for the `sleep` again. Stop the `sleep` if it is still there.

This runs a model and spends money, so it takes someone who is allowed to do that. An agent that may not run `claude` cannot build this task, and then a person does. Keep the limit small with `--max-budget-usd`.

Add to `docs/eval-isolation.md` the date, the Claude Code version, the two group ids and whether the `sleep` outlived the kill. If it did, C4 says to capture an intent for what is left running. That intent goes on a branch of its own, since this task's branch may add no such file under `intent/`.

## Done when

- `docs/eval-isolation.md` gives the date, the Claude Code version, the process group ids of `claude` and of the `sleep`, and whether the `sleep` outlived the kill of `claude`'s group.
- If the `sleep` outlived the kill, an intent for what is left running has a pull request of its own.
- `just check` exits 0.
