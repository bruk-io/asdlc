---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Give git's answers about what a merged branch took in

## What to build

Step 1 of `intent/eval-case-starts-before-merge/plan.md`. It is groundwork for step 2, which decides where a drafted eval case starts and needs these answers from git. All of it is in `src/asdlc/io/git.py`, and each function hands back plain values and decides nothing:

- `merge_bases(root, merge)`: every best common commit of `<merge>^1` and `<merge>^2`, from `git merge-base --all`, as a tuple.
- `merged_parents(root, merge)`: every parent of every merge commit in `<merge>^1..<merge>^2`, from `git rev-list --merges --parents`.
- `first_parents_since(root, merge, left)`: the commits of `git rev-list --first-parent <merge>^1 ^<left>`.
- `merge_changes(root, merge)` becomes `changes_between(root, before, after)`, with the same `(status letter, path)` rows and the same `git diff` flags.

`left_at` stays as it is. `eval_new` in `src/asdlc/cli.py`, the only caller of `merge_changes`, calls `changes_between(root, f"{merge}^1", merge)`, so it drafts what it drafts now.

In `tests/io/test_git.py`, move the existing assertion on `merge_changes` (in `test_a_merge_says_where_its_branch_left_main_and_what_it_brought`) to `changes_between`, and test the three new functions on real history: a branch with main merged into it, a branch that merged only a branch it was stacked on, and two merge parents with two best common commits.

## Done when

- `merge_bases`, `merged_parents`, `first_parents_since` and `changes_between` are in `src/asdlc/io/git.py`, and nothing in `src` or `tests` still names `merge_changes`.
- `tests/io/test_git.py` tests the three new functions on a branch with main merged into it, on a branch that merged only a branch it was stacked on, and on two merge parents with two best common commits, where `merge_bases` gives both.
- `left_at` is unchanged, and `test_eval_new_writes_a_case_from_a_merged_pull_request` in `tests/test_cli.py` passes unchanged.
- `just check` exits 0.
