---
kind: task
step: 4
delivers: [R1, R2, R5, R6, R9, R10, R12]
depends: [02-what-moves-main, 03-grant]
size: 5
---
# Task: Refuse a merge or a push to main

## What to build

Step 4 of the plan: `hook run merge` in `cli.py`, the denial in `presentation/hook.py`, `plugins/asdlc/scripts/run-gate`, the `PreToolUse` entries in `hooks.json` and `README.md`.

It is a 5: several moving parts that block real commands. It is not split, because the hook, the script and the refusal only mean something together.

## Done when

- `just check` passes, and its output is in the pull request.
- With no grant a merge and a push to `main` are denied, with a reason that names the command to ask for.
- With a grant for the session both are let through, and a call with an agent id is not.
- In a repository whose `main` has no `intent/` both are let through.
- With `asdlc` missing or failing, `run-gate` exits 2 in a repository that uses asdlc and 0 elsewhere.
