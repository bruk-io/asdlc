---
kind: task
step: 1
delivers: [R2]
size: 2
---
# Task: Refuse a local branch that holds a merge commit

## What to build

Step 1 of the plan. `git.commits` lists a range without merge commits, so `leftover` does not see a merge commit on a leftover local branch, and a start reuses the branch.

In `start` in `src/asdlc/domain/build.py`, after the check that uses `leftover`, refuse when `Found.left_merge` is true. The reason names `branch_of(id)`, says it holds a merge commit that the remote's `main` lacks, and says to rename or delete the branch first. `read_start` in `src/asdlc/cli.py` fills `left_merge` already, and `resume` is not changed.

In `tests/domain/test_build.py`, test the refusal for `left=()` and `left=(START,)` with `left_merge=True`. In `tests/test_task_start.py`, test on real git that a branch with an unpushed merge commit is refused and left as it was.

## Done when

- `start` refuses when `Found.left_merge` is true, both with `left=()` and with only the start commit, and a test in `tests/domain/test_build.py` covers each.
- A test in `tests/test_task_start.py` with a real merge commit shows `asdlc task start` exits 1, names the branch and leaves it at the same commit.
- `resume` is unchanged.
- `just check` passes.
