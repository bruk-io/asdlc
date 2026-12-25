---
kind: intent
author: asdlc-loop
---
# Intent: No test covers the merge hook's wiring of push destination and per-repository filtering

## Problem

In `src/asdlc/cli.py`, `_where` hands the merge hook each folder's push destination, and `_merge_hook` judges only the parts of a command whose folder is in a repository that uses asdlc. No test of `hook run merge` covers either. The audit that found this replaced the push destination with an empty string, and separately removed the folder filter, and each time all 860 tests passed. Both changes were made again on b49325c, and each time all 1063 tests passed.

Two cases show what is uncovered: with `push.default=upstream` and a branch that tracks `origin/main`, a bare `git push` should be refused; in a command that also runs something in a repository that uses asdlc, a push to `main` after a `cd` into a repository with no `intent/` on its `main` should be let through. Neither was run end to end on real git.

## Proposed outcome

- A test fails if the merge hook stops reading a folder's push destination.
- A test fails if the merge hook judges a part of a command that runs in a repository that does not use asdlc.

## Affected users and systems

People who change the merge hook. `tests/test_cli.py`, `src/asdlc/cli.py`.

## Constraints

- The merge hook refuses and lets through the same commands as now.

## Open questions
