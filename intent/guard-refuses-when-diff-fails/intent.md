---
kind: intent
author: asdlc-loop
---
# Intent: The guard passes everything when git cannot compute the diff

## Problem

When git cannot compute what a branch changed, the guard takes it that the branch changed nothing, and passes it. `changed_since` in `src/asdlc/io/git.py` gives an empty list when `git diff` fails.

An audit reproduced it in a `--depth 1` clone, after `git fetch --depth 1` moved `origin/main`. `git diff origin/main...HEAD` failed with `no merge base` (exit 128). On a branch `spec/a` that changes `code.py`, `asdlc branch check` then exited 0 and the hook allowed the push.

The trigger is narrow. A plain `git fetch` in the shallow clone did not reproduce it in the audit's control run, though that run's output was not a clean comparison. This repository's CI fetches the full history.

`asdlc task stop` reads the changed files the same way. It was not run in this state.

## Proposed outcome

- When git cannot compute what a branch changed, `asdlc branch check` does not exit 0, and says why.
- In the same state, the hook before `git push` refuses the push, and says why.
- In the same state, `asdlc task stop` does not treat the branch as one that changes nothing or one the guard passes.

## Affected users and systems

Anyone who runs the guard or `asdlc task stop` in a clone that lacks part of the history.

## Constraints

- Where git can compute the diff, the guard judges a branch as it does now.
- A branch that changes nothing is still told apart from a diff that failed.

## Open questions
