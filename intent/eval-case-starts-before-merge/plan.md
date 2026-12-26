---
kind: plan
---
# Plan: A case drafted by eval new can be unpassable when main was merged into the pull request's branch

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/evals.py
- src/asdlc/cli.py
- tests/io/test_git.py
- tests/domain/test_eval_cases.py
- tests/test_cli.py
- README.md

## Order of work

### Step 1: give git's answers about what a merged branch took in

Groundwork for step 2, which needs these answers. It adds them in `src/asdlc/io/git.py`, each handing back plain values and deciding nothing:

- `merge_bases(root, merge)`: every best common commit of `<merge>^1` and `<merge>^2`, from `git merge-base --all`, as a tuple.
- `merged_parents(root, merge)`: every parent of every merge commit in `<merge>^1..<merge>^2`, from `git rev-list --merges --parents`.
- `first_parents_since(root, merge, left)`: the commits of `git rev-list --first-parent <merge>^1 ^<left>`.
- `merge_changes(root, merge)` becomes `changes_between(root, before, after)`, with the same `(status letter, path)` rows and the same `git diff` flags.

`left_at` stays as it is. `eval_new` in `src/asdlc/cli.py`, the only caller of `merge_changes`, calls `changes_between(root, f"{merge}^1", merge)`, so it drafts what it drafts now.

In `tests/io/test_git.py`, move the existing assertion on `merge_changes` to `changes_between`, and test the three new functions on real history: a branch with main merged into it, a branch that merged only a branch it was stacked on, and two merge parents with two best common commits.

### Step 2: start a case where the branch last took main in, or refuse
- delivers: R1, R2, R3, R4, R5

In `src/asdlc/domain/evals.py`, add a function that takes `left` (what `left_at` gave), `merge`, the tip (`<merge>^2`), the best common commits, the merged parents and the commits of main since `left`. It returns either a record of `start`, `before` and `after`, or the words of a refusal:

- no merged parent is among the commits of main since `left`: main was not merged in. `start` is `left`, `before` is `<merge>^1` and `after` is the merge, however many best common commits there are.
- one is, and there is one best common commit: `start` and `before` are that commit, and `after` is the tip.
- one is, and there is more than one best common commit: the refusal, which names those commits.

In `Merged`, rename the field `merge` to `graded_at`, and have `drafted` use it. `may_change` and `grading` are still worked out from `changed`.

In `eval_new` in `src/asdlc/cli.py`, keep the refusal for `left_at` giving nothing and ask git for nothing more until it has passed. Then read the tip with `git.commit_at(root, f"{merge}^2")` and the three answers of step 1, and call the function. On a refusal, `raise _fail(message, FAILED)` before anything is written. Otherwise read the changes with `changes_between(root, before, after)` and the `task.md` at `start`, and build `Merged` with `start` and `graded_at=after`.

In `tests/domain/test_eval_cases.py`, update the `merged` helper for the renamed field and test each of the three answers on plain data, including a branch that was not given main and has two best common commits. In `tests/test_cli.py`, next to `test_eval_new_writes_a_case_from_a_merged_pull_request`, draft from a branch that had main merged into it, with main moving on again before the pull request's merge, and read `from`, `graded_at`, `may_change` and `grading` from the written file.

In `README.md`, in the paragraph that starts **Eval cases**, say where a drafted case starts: where the branch's first commit was made, or, when main was merged into the branch, at the newest commit of main the branch holds, graded from the branch's last commit; and that no case is written when there is no one such commit.

`asdlc eval start` and `src/asdlc/io/evals.py` do not change.

## Risks

- The riskiest step is step 2: telling "main was merged in" from "another branch was merged in". Taking a differing best common commit as the sign would move cases that R4 says stay as they are, so the decision goes by the parents of the branch's own merge commits, and the domain tests hold both sides.
- C1: the run starts from a repository newer than the one the work was begun on, which may hold help the author did not have. A branch that merged only the branch it is stacked on is drafted as now, and whether such a case can be passed was not tried.
- C3: a case drafted this way can still be impossible to pass for a reason git does not show. Nothing here runs the checks against the accepted answer.
- The tip and the merge can differ where main moved after the branch last took it in. Grading at the tip leaves those later changes out, as R2 asks, so a mistake that mixes `before` and `after` between the two cases would pass a test whose main did not move. The test in `tests/test_cli.py` moves it.

## Proof

- R1: `tests/test_cli.py`, drafting from a branch that had main merged into it: `from` is the commit of main that was merged in, not the commit the branch's first commit was made on. `tests/domain/test_eval_cases.py`: one best common commit and a merged parent on main gives that commit as `start`.
- R2: the same CLI test: `graded_at` is the merge's second parent, and `grading` does not name a test that reached main after the branch last took it in.
- R3: the same CLI test: `may_change` is exactly the files that `git diff --no-renames --name-only <from> <merge>^2` lists.
- R4: `test_eval_new_writes_a_case_from_a_merged_pull_request` in `tests/test_cli.py` still passes, and the domain tests give `left`, `<merge>^1` and the merge both for a branch with no merge commit and for one that merged only another branch.
- R5: `tests/domain/test_eval_cases.py`: two best common commits and a merged parent on main give a refusal that names both. `tests/io/test_git.py`: `merge_bases` gives both on real history. A person reads in `eval_new` that the refusal comes before `files.write_new`, with status 1.
- All of it: `just check` exits 0.
