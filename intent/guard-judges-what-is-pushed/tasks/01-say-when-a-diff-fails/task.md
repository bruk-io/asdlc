---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Say when what a branch changed cannot be read

## What to build

Step 1 of `intent/guard-judges-what-is-pushed/plan.md`, which is groundwork for steps 3 and 4: both refuse a branch whose changes cannot be read.

`changed_since` in `src/asdlc/io/git.py` returns an empty tuple when `git diff` fails. Have it return the files and, when git fails, what git printed on stderr, or None when it answered, as `uncommitted` in the same file does. This is the shape the spec of `guard-refuses-when-diff-fails` gives it. If that work is already on `main` when this is built, this task is done, and its refusal is the one the later tasks give for each branch.

Otherwise each caller in `src/asdlc/cli.py` (`branch_check`, `_guarded`, `task_stop` and `_guard_hook`) takes the files and drops the message, so it does what it does now.

## Done when

- `changed_since` gives the files with None when git answered, and git's stderr when `git diff` failed.
- `branch_check`, `_guarded`, `task_stop` and `_guard_hook` take the files and drop the message, and no test of those commands changes its expected output.
- `tests/io/test_git.py` asserts the new shape, with a diff with no merge base, a diff of a name git cannot resolve, and an unchanged branch that gives no message.
