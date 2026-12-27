---
kind: intent
author: asdlc-loop
---
# Intent: Text in single quotes is not read as a command by the merge gate

## Problem

`_substituted` in `src/asdlc/domain/shell.py` reads words after their quotes are removed. So it cannot tell a command substitution from the same characters in single quotes, which a shell keeps as text. `acts` in `src/asdlc/domain/merge.py` says each of these merges a pull request or moves `main`, though a shell runs neither substitution:

- `gh pr create --body 'Do not run $(gh pr merge 5) yourself'`
- `git commit -m 'never $(git push origin main)'`

This was run on `main` at 2d8aff2, with `task/x` as the checked-out branch.

## Proposed outcome

- A command that only mentions a merge inside single quotes needs no grant.

## Affected users and systems

Anyone whose commit messages or pull request text quotes commands.

## Constraints

- A substitution that the shell would run is still seen.

## Open questions
