---
kind: intent
author: asdlc-loop
---
# Intent: No test notices if the guard counts main's newer files as the branch's changes

## Problem

The guard judges the files a branch changed since it left main. `changed_since` in `src/asdlc/io/git.py` reads them with `git diff --name-only --no-renames {ref}...{branch}`.

No test notices if that read also counts the files that are newer on main. On main at 18206b0, changing `{ref}...{branch}` to `{ref}..{branch}` and running `uv run pytest -q -n 8` gave 860 passed. The `changed_since` tests read in `tests/io/test_git.py` do not commit to main after the branch leaves it.

With the two-dot form, git would list the files main gained since the branch left it as the branch's own changes. The guard would then be expected to deny a document branch that is behind main. That effect follows from the code and was not run.

## Proposed outcome

- A test fails when the files a branch changed include files that only main changed after the branch left it.
- That test passes on the code as it is.

## Affected users and systems

People who change `asdlc`, and anyone whose branch is behind main when the guard judges it.

## Constraints

- The guard judges a branch as it does now.

## Open questions
