---
kind: intent
author: Bruk Habtu
---
# Intent: Text in single quotes is not read as a command by the merge gate

## Problem

`_substituted` in `src/asdlc/domain/shell.py` reads words after their quotes are removed. So it cannot tell a command substitution from the same characters in single quotes, which a shell keeps as text. From reading the code, `gh pr create --body 'Do not run $(gh pr merge 5) yourself'` is treated as a merge.

This was read from the code. It has not been run.

## Proposed outcome

- A command that only mentions a merge inside single quotes needs no grant.

## Affected users and systems

Anyone whose commit messages or pull request text quotes commands.

## Constraints

- A substitution that the shell would run is still seen.

## Open questions
