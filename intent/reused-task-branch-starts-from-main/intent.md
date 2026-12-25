---
kind: intent
author: asdlc-loop
---
# Intent: A start that reuses a leftover local branch builds the task from an old main

## Problem

`asdlc task start` can build a task from an old `main`. When a local task branch is left over, the start uses it again where it stands, even if the remote's `main` has moved since.

An audit reproduced it on `main` at 202700b. The local task branch held only the start commit, and `main` then gained `dep.py`. `asdlc task start` exited 0, `dep.py` was absent, and the parent of the start commit was not the remote's `main`.

`building-a-task.R1` and the command's help say the branch is made from the remote's `main`. `building-a-task.R5` says a leftover branch is used again when it holds at most a start commit, and the plan says it keeps the start commit it has. Neither says what happens when its base is old.

A leftover can come from a start that was killed before its push, from a branch made by hand, or from a task that was started and then given up by deleting its branch on the remote, which leaves the local one. A start that fails or is stopped with Ctrl-C deletes a local branch it made. `asdlc task stop` merges `main` before it runs the checks.

## Proposed outcome

- After a start that exits 0, the task's branch holds everything on the remote's `main` as the start fetched it, whether or not a local branch was left over.

## Affected users and systems

Anyone who starts a task in a clone that has a leftover local branch for it.

## Constraints

- A local branch with work on it is still refused and named.
- When a start fails, a local branch that was there before it is left as it was.

## Open questions

### Q1: Does a leftover branch whose base is old keep its start commit, with the time it records, or get a new one?
