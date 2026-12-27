---
kind: task
step: 5
delivers: [R11]
depends: [04-merge-gate]
size: 2
---
# Task: A push is not let through because the install failed

## What to build

Step 5 of the plan: the guard's entries in `hooks.json` go through `run-gate` with `"onFailure": "block"`.

It is a 2.

## Done when

- `just check` passes, and its output is in the pull request.
- With no `asdlc` installed, a push in a repository with `intent/` is blocked, and one elsewhere is not.
