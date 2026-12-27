---
kind: spec
---
# Spec: No test covers several ways to merge or move main that the gate refuses

## Requirements

### R1: `just check` fails when the gate stops refusing `git push origin +main`

### R2: `just check` fails when the gate stops refusing `git push --branches origin`

### R3: `just check` fails when the gate stops refusing `git push origin @` run with `main` checked out

### R4: `just check` fails when the gate stops refusing `git push origin 'refs/heads/*:refs/heads/*'`

### R5: `just check` fails when the gate stops refusing the `enablePullRequestAutoMerge` GraphQL mutation

### R6: `just check` fails when the gate stops refusing the `mergeBranch` GraphQL mutation

### R7: `just check` fails when the gate stops refusing a `gh api` request to a merge route that only `--input` marks as a write

The request names no method and has no `-f`, `-F`, `--field` or `--raw-field`.

## Design

Each form is a decision made by `act` in `src/asdlc/domain/merge.py`, so each is tested on plain data in `tests/domain/test_merge.py`. No other file changes, and `merge.py` stays as it is.

One case is added for each requirement, to the parametrized tests that file already has:

| Requirement | Command in the case | Test |
|---|---|---|
| R1 | `git push origin +main` | `test_each_way_a_push_moves_main` |
| R2 | `git push --branches origin` | `test_each_way_a_push_moves_main` |
| R3 | `git push origin @` | `test_a_bare_push_moves_main_when_that_is_where_it_goes` |
| R4 | `git push origin 'refs/heads/*:refs/heads/*'` | `test_each_way_a_push_moves_main` |
| R5 | `gh api graphql -f query='mutation { enablePullRequestAutoMerge(input: {}) { x } }'` | `test_each_way_of_merging` |
| R6 | `gh api graphql -f query='mutation { mergeBranch(input: {}) { x } }'` | `test_each_way_of_merging` |
| R7 | `gh api repos/o/r/merges --input body.json` | `test_each_way_of_merging` |

R3's case goes in the test that runs a line twice, with `main` checked out and with another branch, because `@` names `main` only in the first.

Each case is proved by removing its form's handling from `merge.py`, seeing that the case fails, and putting the handling back.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The gate refuses and allows the same commands as now. | The design changes only `tests/domain/test_merge.py`. |
| No existing check or test is weakened. | The design only adds cases: no test, case or assertion that is there now is removed or changed. |

## Open questions from intent

## Areas of concern
