---
kind: task
step: 3
delivers: [R3, R4, R7, R8]
depends: [01-hook-facts]
size: 3
---
# Task: The grant, typed by a person

## What to build

Step 3 of the plan: the `allow-merge` skill, `src/asdlc/io/grants.py`, `hook run grant` and `hook run revoke`, their entries in `hooks.json`, and the change to `tests/test_evals.py` that the spec's C6 allows. The command name and the input's fields are as task 01 found them.

It is a 3.

## Done when

- `just check` passes, and its output is in the pull request.
- A `UserPromptExpansion` of the command writes a grant for its session, and `revoke` removes it.
- A session id with any other character than letters, digits, `-` and `_` writes nothing.
- A skill the model can load with no eval cases still fails `just check`.
