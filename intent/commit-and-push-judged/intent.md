---
kind: intent
author: asdlc-loop
---
# Intent: A commit made in the same command as a push is never judged

## Problem

The guard hook runs before the command does, and judges what is committed at that moment. When one command line commits and then pushes, the commit does not exist yet, so what it holds is not judged and goes up with the push.

This was reproduced on `main` at 202700b with `asdlc hook run guard`. On branch `spec/a` with a code change staged, `git add -A && git commit -m x && git push` got no output, so it was allowed. With the same change committed first, a plain `git push` was denied for `code.py`.

The README says of the guard before a push that it "Sees every committed change however it was written".

## Proposed outcome

- A commit made in the same command line as a push does not reach the remote unless the guard allows its files.
- When such a line is refused, the reason says how to push so that it can be judged.

## Affected users and systems

Anyone with the plugin whose agent commits and pushes in one command.

## Constraints

- A push on its own is judged as now.

## Open questions

### Q1: Should such a line be refused outright, or only when what it would commit breaks a rule?

### Q2: Which other commands before a push on the same line, such as a merge, rebase or switch, change what is pushed and need the same treatment?
