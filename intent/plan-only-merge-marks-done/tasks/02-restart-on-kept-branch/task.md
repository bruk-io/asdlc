---
kind: task
step: 2
delivers: [R3, R4]
depends: [01-read-past-plan-merges]
size: 5
---
# Task: Start such a task again on its kept branch

## What to build

Step 2 of `intent/plan-only-merge-marks-done/plan.md`, which delivers R3 and R4 of the spec beside it: `asdlc task start` starts a task again after a merge of its plan alone, when the old branch was kept. It builds on task `01-read-past-plan-merges`, which gives the branches read past and `Found.tip`.

- `src/asdlc/io/git.py`: `push_claim` takes the commit the lease expects, empty by default, which still means the branch must not exist.
- `src/asdlc/domain/build.py`: `start` puts that commit on `Start`, which is `Found.tip` when the branch is read past and empty otherwise. A local branch left at the old tip is already moved to the remote's `main`, because it is stale.
- The same file: `claimed` takes the expected commit too. With none, only `*` is a claim. With one, only the flag for a fast-forward, a space, is: the new tip holds `main`, which holds the old one. `lost_claim` also takes it, and reads a `!` answer with the remote's branch still at that commit as the remote refusing the push, not as another start.
- `src/asdlc/cli.py`: `_carry_out` pushes with that commit and asks `claimed` in place of comparing the flag with `*`.

Undoing a start whose draft cannot be opened stays as it is: it deletes the branch, and all a kept branch held is on `main`.

This is a 5: it changes how a claim is made, and a wrong lease or flag would let two clones both start one task, or refuse every restart. It is not split, because the lease, the flags that count as a claim and the reason for a lost one are one rule: a part alone would push one way and read the answer another.

## Done when

- After a plan-only merge, `task start` succeeds with the branch deleted and with it kept, locally and on the remote. The branch holds the remote's `main`, the plan and the start commit, and a draft is opened (`tests/test_task_start.py`).
- What `claimed` and `lost_claim` answer is tested for each push flag, with and without an expected commit (`tests/domain/test_build.py`).
- Of two clones that move one kept branch, one push is taken and the other changes nothing (`tests/io/test_git.py`).
- `just check` passes.
