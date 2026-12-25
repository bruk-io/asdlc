---
kind: intent
author: asdlc-loop
---
# Intent: No test covers several ways to merge or move main that the gate refuses

## Problem

The merge gate refuses several ways to merge or to move `main` that no test covers, so it can lose any of them and `just check` still passes.

An audit, in a clone at `182b120`, removed the handling of each of these from `src/asdlc/domain/merge.py`, one at a time, and ran the full suite. Each run gave 860 passed:

- the `+` in front of a refspec (`git push origin +main`)
- `--branches`
- `@` as the name of the current branch
- the destination `*` (`refs/heads/*:refs/heads/*`)
- the `enablePullRequestAutoMerge` GraphQL mutation
- the `mergeBranch` GraphQL mutation
- `gh api --input` as a sign that a request writes

The unchanged code gates all seven. This is a gap in the tests, not a live defect. The only force push to `main` in the tests is `+task/x:refs/heads/main`, which has a colon and does not depend on the `+` being removed from the destination.

## Proposed outcome

- `just check` fails when the gate stops refusing any one of the seven forms above.

## Affected users and systems

Anyone who relies on the merge gate, and whoever changes `src/asdlc/domain/merge.py`.

## Constraints

- The gate refuses and allows the same commands as now.
- No existing check or test is weakened.

## Open questions

