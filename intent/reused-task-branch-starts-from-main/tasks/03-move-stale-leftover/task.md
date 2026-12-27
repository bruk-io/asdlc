---
kind: task
step: 3
delivers: [R1]
depends: [01-refuse-merge-commit, 02-put-back-reused-branch]
size: 3
---
# Task: Move a stale leftover to the remote's main

## What to build

Step 3 of the plan. A leftover is stale when the remote's `main` has a commit the branch lacks. It needs the refusal from `01-refuse-merge-commit`, so that only a branch with no work on it is moved, and the putting back from `02-put-back-reused-branch`, so that no start moves a branch it cannot put back.

In `read_start` in `src/asdlc/cli.py`, fill a new field `Found.stale`: true when there is a local branch and `git.lacks(root, branch, git.REMOTE_MAIN)` is true.

In `src/asdlc/domain/build.py`, `Start` gains a field `stale`. For a stale leftover that is not refused, `start` answers `reuse=True`, `stale=True` and `started=False`. A branch that holds all of `main` is decided as it is today.

In `src/asdlc/io/git.py`, add a function that puts a local branch at a ref and switches to it, whether or not the branch is checked out (`git switch --no-track --force-create`), then removes any upstream the branch had. Git cannot write its configuration in a sandboxed session (see `switch_from_remote`), so a failure to remove the upstream is ignored.

In `_carry_out` in `src/asdlc/cli.py`, use it with `git.REMOTE_MAIN` when `start.stale` is true. `started` is false, so the existing `git.commit_empty` call records a new start commit with the time of this start (the spec's C1). It does not merge `main` into the leftover.

In `tests/domain/test_build.py`, add `stale=False` to `CLEAR` and test both answers. In `tests/test_task_start.py`, add `stale` to the `Found` that `read_start` is compared with, and have `main` move on the remote under a leftover with and without a start commit, with the checkout on `main` and on the leftover. In `tests/io/test_git.py`, test the new function, including a branch that had `origin/main` as its upstream.

The plan for `plan-only-merge-marks-done` changes the same code and was not on `main` when this task was cut. If its build is merged first, use the field of `Start` and the move in `_carry_out` that it added, as the spec's design says. Merge `main` into this branch and check `task_start` and `_put_back` again, as other work on `src/asdlc/cli.py` may be merged first.

## Done when

- A start from a stale leftover, with and without a start commit, from `main` and from the leftover, exits 0, `git rev-list --count <branch>..origin/main` prints 0, and the parent of the start commit is the remote's `main`.
- Where git can write its configuration, the new function in `src/asdlc/io/git.py` leaves the branch it moved with no upstream, even one that had `origin/main`, and a successful start still ends with `origin/<branch>` as the upstream.
- A leftover that holds all of `main` is used as before, with the start commit it has.
- A failed start from a stale leftover leaves the local branch at the commit it was at before, and a test shows it.
- `tests/domain/test_build.py` covers the decision for a stale leftover and for one that is not, and `tests/io/test_git.py` covers the new function.
- `just check` passes.
