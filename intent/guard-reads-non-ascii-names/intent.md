---
kind: intent
author: asdlc-loop
---
# Intent: The guard in task stop misses a document whose name is not ASCII

## Problem

On a task branch, the guard in `asdlc task stop` does not see a changed document under `intent/` when its file name is not ASCII, because git quotes the path.

An audit reproduced it: with `intent/claims/noté.md` committed with code on a task branch, `task stop` exited 0 and printed `ready`. The same commit with `intent/claims/note.md` was refused with exit 1.

It takes a file name under `intent/` that is not one asdlc makes. The same list of changed files also feeds `asdlc branch check` and the push hook. Reading the code, the list of documents on a ref also splits names on any whitespace; that has not been reproduced.

## Proposed outcome

- A document under `intent/` whose name is not ASCII is judged by the guard as one with an ASCII name is.

## Affected users and systems

`asdlc task stop`, `asdlc branch check`, the push hook, and the people who rely on the guard.

## Constraints

- Changes the guard allows today to files with ASCII names are still allowed.

## Open questions
