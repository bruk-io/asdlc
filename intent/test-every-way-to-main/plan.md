---
kind: plan
---
# Plan: No test covers several ways to merge or move main that the gate refuses

## Files that change

- tests/domain/test_merge.py

## Order of work

### Step 1: a case for each form that no test covers
- delivers: R1, R2, R3, R4, R5, R6, R7

Add one case for each requirement to the parametrized tests in `tests/domain/test_merge.py`, as the spec's design lays out:

- `test_each_way_a_push_moves_main`: `git push origin +main`, `git push --branches origin` and `git push origin 'refs/heads/*:refs/heads/*'`.
- `test_a_bare_push_moves_main_when_that_is_where_it_goes`: `git push origin @`.
- `test_each_way_of_merging`: `gh api graphql` with `enablePullRequestAutoMerge`, the same with `mergeBranch`, and `gh api repos/o/r/merges --input body.json`.

`src/asdlc/domain/merge.py` does not change.

## Risks

A case can pass for a reason other than the form it names, such as a `-f` that marks a request as a write when `--input` is what is under test. Each case is therefore proved against `merge.py` with its form's handling removed.

## Proof

Each requirement is met by its case in `tests/domain/test_merge.py`, which passes on `merge.py` as it is and fails when the handling is removed.

- R1: `git push origin +main`, with the `removeprefix("+")` in `_names_main` removed.
- R2: `git push --branches origin`, with `"--branches" in flags` removed.
- R3: `git push origin @`, with `"@"` taken out of the names for the current branch.
- R4: the `refs/heads/*` push, with `name == "*"` removed.
- R5: the `enablePullRequestAutoMerge` mutation, with its name taken out of `_MUTATIONS`.
- R6: the `mergeBranch` mutation, with its name taken out of `_MUTATIONS`.
- R7: the `--input` request, with `"--input"` taken out of what marks a write.
