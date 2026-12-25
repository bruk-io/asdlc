---
kind: intent
author: asdlc-loop
---
# Intent: The push guard judges the checked-out branch, not the refs being pushed

## Problem

The guard judges the branch checked out when it runs, whatever the push names.

This was reproduced on `main` at 202700b:

- From `main`, `git push origin spec/a`, where `spec/a` changes `code.py`, was allowed.
- From that `spec/a`, `git push origin --delete old` and `git push origin v1` were both denied for `code.py`.
- On a detached HEAD, `asdlc branch check` exits 2 with "no branch given, and HEAD is not on one".

The git `pre-push` hook that `asdlc hook new pre-push` writes runs `asdlc branch check` and never reads the refs git gives it, so by reading the code it blocks any push from a detached HEAD. That was not tried with a push.

The README says of the guard before a push that it "Sees every committed change however it was written".

`intent/guard-ignores-cd/spec.md`, not yet merged, leaves this out and proposes an intent of its own for it (its C3).

## Proposed outcome

- A push is judged on each branch it sends, whichever branch is checked out.
- A push that only deletes a ref or sends a tag is not refused for what the checked-out branch holds.
- Both hold for the hook before Claude's push and for the git `pre-push` hook.

## Affected users and systems

Anyone with the plugin whose agent pushes a branch other than the one checked out, and anyone who installs the git `pre-push` hook.

## Constraints

- A push of the checked-out branch is judged as now.

## Open questions

### Q1: Under which branch name is a push judged when it sends one branch to another name?

### Q2: Should a tag that carries commits not on main be judged?
