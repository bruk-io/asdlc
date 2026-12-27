---
kind: task
step: 2
delivers: [R1, R2, R3, R4, R5]
depends: [01-merged-branch-git-answers]
size: 3
---
# Task: Start a case where the branch last took main in, or refuse

## What to build

Step 2 of `intent/eval-case-starts-before-merge/plan.md`, which delivers R1 to R5 of `spec.md` beside it. It uses `merge_bases`, `merged_parents`, `first_parents_since` and `changes_between` in `src/asdlc/io/git.py`, which task `01-merged-branch-git-answers` adds.

In `src/asdlc/domain/evals.py`, add a function that takes `left` (what `git.left_at` gave), `merge`, the tip (`<merge>^2`), the best common commits, the merged parents and the commits of main since `left`. It returns either a record of `start`, `before` and `after`, or the words of a refusal:

- no merged parent is among the commits of main since `left`: main was not merged in. `start` is `left`, `before` is `<merge>^1` and `after` is the merge, however many best common commits there are.
- one is, and there is one best common commit: `start` and `before` are that commit, and `after` is the tip.
- one is, and there is more than one best common commit: the refusal, which names those commits.

Go by the parents of the branch's own merge commits, not by whether the best common commit differs from `left`: a branch that only merged the branch it is stacked on can differ too, and R4 says it is drafted as now.

In `Merged`, rename the field `merge` to `graded_at`, and have `drafted` use it. `may_change` and `grading` are still worked out from `changed`.

In `eval_new` in `src/asdlc/cli.py`, keep the refusal for `left_at` giving nothing and ask git for nothing more until it has passed. Then read the tip with `git.commit_at(root, f"{merge}^2")` and the three answers above, and call the new function. On a refusal, `raise _fail(message, FAILED)` before anything is written. Otherwise read the changes with `git.changes_between(root, before, after)` and the `task.md` at `start`, and build `Merged` with `start` and `graded_at=after`.

In `tests/domain/test_eval_cases.py`, update the `merged` helper for the renamed field and test each of the three answers on plain data, including a branch that was not given main and has two best common commits. In `tests/test_cli.py`, next to `test_eval_new_writes_a_case_from_a_merged_pull_request`, draft from a branch that had main merged into it, with main moving on again before the pull request's merge, and read `from`, `graded_at`, `may_change` and `grading` from the written file.

In `README.md`, in the paragraph that starts **Eval cases**, say where a drafted case starts: where the branch's first commit was made, or, when main was merged into the branch, at the newest commit of main the branch holds, graded from the branch's last commit; and that no case is written when there is no one such commit.

`asdlc eval start` and `src/asdlc/io/evals.py` do not change.

## Done when

- In the new test in `tests/test_cli.py`, `from` is the commit of main that was merged into the branch and `graded_at` is the merge's second parent.
- In that test, `may_change` is exactly the files `git diff --no-renames --name-only <from> <merge>^2` lists, and `grading` does not name a test that reached main after the branch last took it in.
- `tests/domain/test_eval_cases.py` gives `left`, `<merge>^1` and the merge for a branch with no merge commit and for one that merged only another branch, also with two best common commits.
- `tests/domain/test_eval_cases.py` gives a refusal that names both commits when main was merged in and there are two best common commits.
- In `eval_new`, the refusal comes before `files.write_new` and exits 1.
- `test_eval_new_writes_a_case_from_a_merged_pull_request` passes unchanged.
- `README.md` says where a drafted case starts and when none is written.
- `just check` exits 0.
