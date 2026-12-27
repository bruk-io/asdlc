---
kind: plan
---
# Plan: A start that reuses a leftover local branch builds the task from an old main

## Files that change

- src/asdlc/cli.py
- src/asdlc/domain/build.py
- src/asdlc/io/git.py
- tests/domain/test_build.py
- tests/io/test_git.py
- tests/test_task_start.py

## Order of work

### Step 1: Refuse a local branch that holds a merge commit
- delivers: R2

In `start` in `src/asdlc/domain/build.py`, after the check that uses `leftover`, refuse when `Found.left_merge` is true. The reason names `branch_of(id)`, says it holds a merge commit that the remote's `main` lacks, and says to rename or delete the branch first. `read_start` in `src/asdlc/cli.py` fills `left_merge` already, and `resume` is not changed.

In `tests/domain/test_build.py`, test the refusal for `left=()` and `left=(START,)` with `left_merge=True`. In `tests/test_task_start.py`, test on real git that a branch with an unpushed merge commit is refused and left as it was, as `git.commits` does not list merge commits.

### Step 2: Put a reused branch back where it was when a start fails
- delivers: R3

This comes before step 3, so that no start moves a branch it cannot put back.

In `src/asdlc/io/git.py`, add two functions: one moves a local branch that is not checked out to a commit (`git branch --force`), and one moves the checked-out branch to a commit (`git reset --keep`). Each says whether git did it.

In `task_start` in `src/asdlc/cli.py`, when the decision is a `build.Start` with `reuse` true, read the branch's commit with `git.commit_at(root, f"refs/heads/{branch}")` before `_carry_out`, and hand it to `_put_back`. `_put_back` then:

- when `position` is the branch, resets the checkout to that commit, where today it returns at once
- otherwise switches back as it does today, then moves the branch to that commit
- warns, naming the commit, when git will not move the branch

A `--resume` hands over no commit, so it is put back as it is today. A branch the run made is still deleted.

In `tests/test_task_start.py`, start from a leftover with no start commit, so the start adds one and then fails, with the checkout on `main` and on the leftover. Cover a push that claims nothing, a pull request that cannot be opened and a `KeyboardInterrupt` raised as the draft is opened. In `tests/io/test_git.py`, test the two new functions.

### Step 3: Move a stale leftover to the remote's main
- delivers: R1

In `read_start` in `src/asdlc/cli.py`, fill a new field `Found.stale`: true when there is a local branch and `git.lacks(root, branch, git.REMOTE_MAIN)` is true.

In `src/asdlc/domain/build.py`, `Start` gains a field `stale`. For a stale leftover that is not refused, `start` answers `reuse=True`, `stale=True` and `started=False`. A branch that holds all of `main` is decided as it is today.

In `src/asdlc/io/git.py`, add a function that puts a local branch at a ref and switches to it, whether or not the branch is checked out (`git switch --no-track --force-create`), then removes any upstream the branch had. Git cannot write its configuration in a sandboxed session (see `switch_from_remote`), so a failure to remove the upstream is ignored.

In `_carry_out` in `src/asdlc/cli.py`, use it with `git.REMOTE_MAIN` when `start.stale` is true. `started` is false, so the existing `git.commit_empty` call records a new start commit with the time of this start. It does not merge `main` into the leftover.

In `tests/domain/test_build.py`, add `stale=False` to `CLEAR` and test both answers. In `tests/test_task_start.py`, add `stale` to the `Found` that `read_start` is compared with, and have `main` move on the remote under a leftover with and without a start commit, with the checkout on `main` and on the leftover. In `tests/io/test_git.py`, test the new function, including a branch that had `origin/main` as its upstream.

## Risks

- Step 2 is the riskiest: it resets the checked-out branch on a failure path. `start` refuses a checkout with uncommitted changes first, and `git reset --keep` refuses rather than writes over a change made since.
- Step 3 moves a branch that may have been made by hand. It only moves one that `leftover` accepts and step 1 does not refuse, so no commit with work is dropped.
- C1: a stale leftover's old start time is lost. The spec records the decision to give it a new one, so no step waits on it.
- plan-only-merge-marks-done is accepted and changes the same code. When this plan was written it had no plan on `main`. Whichever is built second uses the field of `Start` and the move in `_carry_out` that the first added, as the spec's design says.
- Other work on `src/asdlc/cli.py` may be merged first. Merge `main` into the task's branch and check `task_start` and `_put_back` again.

## Proof

- R1: `tests/test_task_start.py`, a leftover whose base is old, with and without a start commit, started from `main` and from the leftover. The start exits 0, `git rev-list --count <branch>..origin/main` prints 0, and the parent of the start commit is the remote's `main`. `tests/domain/test_build.py` covers the decision.
- R2: `tests/domain/test_build.py` for the refusal, and `tests/test_task_start.py` for a real merge commit: the command exits 1, names the branch, and the branch is at the same commit.
- R3: `tests/test_task_start.py`, each failure in step 2, and one with a stale leftover after step 3: the local branch is at the commit it was at before.
- `just check` passes.
