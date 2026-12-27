---
kind: plan
---
# Plan: A resume that cannot create a folder names no files left behind

## Files that change

- src/asdlc/domain/build.py
- src/asdlc/cli.py
- tests/domain/test_build.py
- tests/test_task_start.py
- README.md

## Order of work

### Step 1: Name what every failed merge left, with a reason that fits
- delivers: R1, R2, R3, R4

`_carry_on` in `src/asdlc/cli.py` no longer raises for a merge that failed with none in progress: it gives back what git printed, and `task_start` puts the checkout back, reads what is uncommitted and refuses. `uncreated_merge` in `src/asdlc/domain/build.py` becomes `failed_merge`, which chooses the reason from what git printed. The help of `task start` and the README say what a failed merge leaves. Nothing is cleaned up or restored.

## Risks

A change in git's words would give the general reason, which shows what git said and names the paths as the others do. `uncreated` is unchanged, so what a switch refuses does not change.

## Proof

- R1: the resume tests in `tests/test_task_start.py` for a folder, a submodule, an untracked file in the way and an unset committer.
- R2: the folder and submodule resume tests, and the domain test of each reason.
- R3: the domain test of each reason, and the unset committer test.
- R4: the folder resume test, where the paths left are still there and are named.
