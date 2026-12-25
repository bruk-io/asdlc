---
kind: task
step: 2
delivers: [R3]
size: 3
---
# Task: Put a reused branch back where it was when a start fails

## What to build

Step 2 of the plan. Today `_put_back` in `src/asdlc/cli.py` keeps a local branch that was there before the start and does not undo a start commit added to it, and does nothing when the checkout started on that branch.

In `src/asdlc/io/git.py`, add two functions: one moves a local branch that is not checked out to a commit (`git branch --force`), and one moves the checked-out branch to a commit (`git reset --keep`). Each says whether git did it.

In `task_start` in `src/asdlc/cli.py`, when the decision is a `build.Start` with `reuse` true, read the branch's commit with `git.commit_at(root, f"refs/heads/{branch}")` before `_carry_out`, and hand it to `_put_back`. `_put_back` then:

- when `position` is the branch, resets the checkout to that commit, where today it returns at once
- otherwise switches back as it does today, then moves the branch to that commit
- warns, naming the commit, when git will not move the branch

A `--resume` hands over no commit, so it is put back as it is today. A branch the run made is still deleted.

In `tests/test_task_start.py`, start from a leftover with no start commit, so the start adds one and then fails, with the checkout on `main` and on the leftover. Cover a push that claims nothing, a pull request that cannot be opened and a `KeyboardInterrupt` raised as the draft is opened. In `tests/io/test_git.py`, test the two new functions.

The plan names this as its riskiest step, as it resets the checked-out branch on a failure path. `start` refuses a checkout with uncommitted changes first, and `git reset --keep` refuses rather than writes over a change made since.

## Done when

- After each of the three failures, with the checkout on `main` and on the leftover, the local branch is at the commit it was at before, and a test in `tests/test_task_start.py` shows it.
- When git will not move the branch, a warning names the commit.
- A failed `--resume` is put back as before, and a branch the run made is still deleted.
- Each of the two new functions in `src/asdlc/io/git.py` has a test in `tests/io/test_git.py`.
- `just check` passes.
