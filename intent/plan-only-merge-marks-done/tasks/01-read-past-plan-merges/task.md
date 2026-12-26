---
kind: task
step: 1
delivers: [R1, R2, R5]
size: 5
---
# Task: Read a merge of a task's plan alone as neither done nor started

## What to build

Step 1 of `intent/plan-only-merge-marks-done/plan.md`, which delivers R1, R2 and R5 of the spec beside it. A task of size 8 stops with a draft pull request that holds only its plan, `intent/<slug>/tasks/<task>/plan.md`. Today any merge of `task/<slug>/<task>` makes the task done.

- `src/asdlc/domain/tasks.py`: `merged_branches` takes each merge as its subject and the files it brought. It counts a merge of `task/<slug>/<task>` unless the one file it brought is that task's own plan. Match the path by its end, on a whole folder name, so a `--root` below the top of the repository works. A merge of any other branch, and a merge that brings no file, count as today. `changed_intents` hands it the pairs it has.
- The same file: add a function that gives the branches to read past, which are those with a plan-only merge, no merge that counts, and no ref with a commit that `main` lacks. `stated` takes that last set (the branches whose refs hold no such commit) as an argument, and takes the branches read past out of `branches` before it adds the branches of draft pull requests.
- `src/asdlc/io/git.py`: add a function that gives the branches, without `origin/`, whose every ref, local and remote, holds no commit that a given ref lacks (`git for-each-ref --no-merged <ref>` names the others). Use the existing `merges` wherever `merge_subjects` is used, and remove `merge_subjects` and its test in `tests/io/test_git.py`.
- `src/asdlc/cli.py`: `_merged`, `_tasks` and `read_start` hand over these facts.
- `src/asdlc/domain/build.py`: `Found.merges` holds the pairs and `Found` gains the new set, which `start`, `resume` and `stop` hand to `stated`. `Found` also gains `tip`, the commit the remote's branch for the task was read at, or None.
- The same file: a branch read past can still be on the remote, so neither `resume` nor `stop` may treat it as started. `resume` refuses with a reason that says to run `asdlc task start <slug>/<task>` and does not say the branch is not on the remote. `stop` gives the same reason in place of naming a resume.
- `README.md`: the paragraph that says a task is "done because it was merged" says that a merge of the task's own plan alone does not count.

Starting such a task again on a branch that was kept is step 2, a task of its own. Until it is built, `task start` on a kept branch fails.

This is a 5: it changes how the state of every task is worked out, and reaches the domain, `io` and the command together. It is not split, because the new shape of the merges and the branches read past have to reach every caller at once: a part alone would leave a task that reads as `ready` while `resume` and `stop` still treat it as started.

## Done when

- A merge that brought only a task's plan, with or without a folder before `intent/`, leaves a task of each size not done, and a task that depends on it waiting (`tests/domain/test_tasks.py`).
- After such a merge `task list`, `task show`, `intent list`, `intent show` and `requirement list` do not read the task or its requirements as done or built (`tests/test_cli.py`).
- Such a task reads `ready` with its branch gone and with it kept, `claimed` when a ref holds a commit `main` lacks, and `waiting` when a dependency is not done (`tests/domain/test_tasks.py`).
- A later merge with code after a plan-only one, and one merge with the plan and code, both read `done` (`tests/domain/test_tasks.py`).
- The new function in `io/git.py` is tested for a local and a remote ref (`tests/io/test_git.py`).
- `resume` and `stop` refuse a branch read past with the reason above (`tests/domain/test_build.py`).
- `merge_subjects` is gone, and `README.md` says a plan-only merge does not count.
- `just check` passes.
