---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Read a GitHub write call and say whether its branch is main

## What to build

Step 1 of the plan: groundwork for `asdlc hook run write` (step 3). No hook or command changes here.

In `src/asdlc/io/hook.py`, add a frozen dataclass for a write to a GitHub repository (`owner`, `repo`, `branch`, `cwd`, `session`, `agent`) and a reader for it, beside `read_gated_call`. The reader takes a hook payload whose `tool_name` matches `mcp__.*__(push_files|create_or_update_file|delete_file)` and gives the fields of `tool_input`. It gives nothing for any other call, and for one with no `owner` or no `repo`. A `branch` that is missing, empty or not a string is read as empty. `cwd`, `session` and `agent` are read as `read_gated_call` reads them.

In `src/asdlc/domain/merge.py`, add a function that says whether a named branch is `main`: true for empty, `main` and `refs/heads/main`, false for any other. Such a write is `Act.PUSH`, so `refusal` judges it as it is and does not change.

## Done when

- `tests/io/test_hook.py` covers each of the three tools, another tool, a call with no `owner`, one with no `repo` and one with no `branch`.
- `tests/domain/test_merge.py` covers an empty branch, `main`, `refs/heads/main` and another branch.
- `just check` passes.
