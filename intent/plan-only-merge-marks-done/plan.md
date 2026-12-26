---
kind: plan
---
# Plan: Merging only a task's plan does not finish the task

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/tasks.py
- src/asdlc/domain/build.py
- src/asdlc/cli.py
- README.md
- tests/io/test_git.py
- tests/domain/test_tasks.py
- tests/domain/test_build.py
- tests/test_cli.py
- tests/test_task_start.py
- tests/test_task_stop.py

## Order of work

### Step 1: Work out done and ready from the files each merge brought
- delivers: R1, R2, R5

In `src/asdlc/domain/tasks.py`, `merged_branches` takes each merge as its subject and its files. It counts a merge of `task/<slug>/<task>` unless the one file it brought is `intent/<slug>/tasks/<task>/plan.md`. The path is matched by its end, on a whole folder name, so a `--root` below the top of the repository works. A merge of any other branch, and a merge that brings no file, count as today. `changed_intents` hands it the pairs it has.

Add a function there that gives the branches to read past: those with a plan-only merge, no merge that counts, and no ref with a commit that `main` lacks. `stated` takes that last set as an argument and takes the branches read past out of `branches` before it adds the branches of draft pull requests.

In `src/asdlc/io/git.py`, add a function that gives the branches, without `origin/`, whose every ref, local and remote, holds no commit that a given ref lacks (`git for-each-ref --no-merged <ref>` names the others). Use the existing `merges` wherever `merge_subjects` is used, and remove `merge_subjects` and its test.

In `src/asdlc/cli.py`, `_merged`, `_tasks` and `read_start` hand over these facts. In `src/asdlc/domain/build.py`, `Found.merges` holds the pairs and `Found` gains the new set, which `start`, `resume` and `stop` hand to `stated`. `Found` also gains `tip`, the commit the remote's branch for the task was read at, or None.

A branch read past can still be on the remote, so in `build.py` neither `resume` nor `stop` may treat it as started. `resume` refuses with a reason that says to run `asdlc task start <slug>/<task>` and does not say the branch is not on the remote. `stop` gives the same reason in place of naming a resume.

In `README.md`, the paragraph that says a task is "done because it was merged" says that a merge of the task's own plan alone does not count.

### Step 2: Start such a task again on its kept branch
- delivers: R3, R4

In `src/asdlc/io/git.py`, `push_claim` takes the commit the lease expects, empty by default, which still means the branch must not exist.

In `src/asdlc/domain/build.py`, `start` puts that commit on `Start`: `Found.tip` when the branch is read past, and empty otherwise. A local branch left at the old tip is already moved to the remote's `main`, because it is stale. `claimed` takes the expected commit too. With none, only `*` is a claim. With one, only the flag for a fast-forward, a space, is: the new tip holds `main`, which holds the old one. `lost_claim` also takes it, and reads a `!` answer with the remote's branch still at that commit as the remote refusing the push, not as another start.

In `src/asdlc/cli.py`, `_carry_out` pushes with that commit and asks `claimed` in place of comparing the flag with `*`. Undoing a start whose draft cannot be opened stays as it is: it deletes the branch, and all a kept branch held is on `main`.

### Step 3: Ask for the plan first only when `main` has none
- delivers: R6

In `src/asdlc/domain/build.py`, `faults` takes whether the task's plan is on `main`. The rule that a task of size 8 starts with its own plan alone applies only when it is not. The rule about the intent's `plan.md` is unchanged. In `src/asdlc/cli.py`, `_faults` passes `task.has_plan`, which is read from the documents on the remote's `main`. In `README.md`, the sentence on the two commit rules says that the second applies only to a task whose plan is not on `main`.

## Risks

- Step 2 is the riskiest, because it changes how a claim is made. A wrong lease or flag would let two clones both start one task, or refuse every restart.
- Between the merge of step 1 and of step 2, a task whose branch was kept reads as `ready` and `task start` fails on it, with a reason that blames another start. A branch deleted on merge starts normally. Step 2 should follow soon.
- A mistake in `merged_branches` changes the state of every task, so work that was merged could read as `ready`.
- C1: a plan-only merge stays possible. No step refuses one.
- C2: a merge that brings no file still marks the task done. No step changes that.
- C3: the measures still count a plan-only merge as a merged pull request. `src/asdlc/domain/measures.py` is not changed.

## Proof

- R1: `tests/domain/test_tasks.py`: a merge that brought only the task's plan, with and without a folder before `intent/`, leaves a task of each size not done and a dependent task waiting. `tests/test_cli.py`: after such a merge `task list`, `task show`, `intent list`, `intent show` and `requirement list` do not read the task or its requirements as done or built.
- R2: `tests/domain/test_tasks.py`: the task reads `ready` with the branch gone and with it kept, `claimed` when a ref holds a commit `main` lacks, and `waiting` when a dependency is not done. `tests/io/test_git.py`: the new function, for a local and a remote ref.
- R3: `tests/test_task_start.py`: after a plan-only merge, `task start` succeeds with the branch deleted and with it kept, locally and on the remote; the branch holds the remote's `main`, the plan and the start commit, and a draft is opened.
- R4: `tests/domain/test_build.py`: what `claimed` and `lost_claim` answer for each push flag, with and without an expected commit. `tests/io/test_git.py`: of two clones that move one kept branch, one push is taken and the other changes nothing.
- R5: `tests/domain/test_tasks.py`: a later merge with code after a plan-only one, and one merge with the plan and code, both read `done`.
- R6: `tests/domain/test_build.py`: a size 8 task whose first commit is code is at fault with no plan on `main` and not with one. `tests/test_task_stop.py`: `task stop` marks the second one ready.
- All of them: `just check` passes.
