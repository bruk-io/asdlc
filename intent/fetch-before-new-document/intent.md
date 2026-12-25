---
kind: intent
author: asdlc-loop
---
# Intent: Spec, plan and task commands refuse a just-merged document because nothing fetches first

## Problem

A command that makes the next document refuses to start when the document before it has just been merged on the remote, because the clone has not fetched. An audit of this repository reproduced this at commit 202700b, with a bare remote and two clones. The intent was merged and pushed from one clone, and the other had not fetched:

- `asdlc spec new demo` and `asdlc branch new spec/demo` printed "cannot start 'spec/demo': intent/demo/intent.md is not on main yet" and exited 1.
- `asdlc plan new demo` said the same about `spec.md`.
- After `git fetch`, `asdlc spec new demo` succeeded.

The message says the document is not on `main`, although it is on the remote's `main`. The skills for specs, plans and tasks have no fetch step, and say to stop and ask for the merge. `asdlc task new` was not tried.

Nothing is lost or written wrongly, and one `git fetch` recovers.

## Proposed outcome

- In a clone that has not fetched since the document before was merged, `spec new`, `plan new`, `task new` and `branch new` start without anyone running `git fetch`.
- When the remote cannot be reached and a command refuses, the person can tell that what it read may be out of date.

## Affected users and systems

People and agents who work from more than one clone, or whose documents are merged on GitHub, and who then start the next document.

## Constraints

- The commands still work in a repository with no remote, and when the fetch fails.
- A fetch never asks for credentials and gives up after a time limit, as for the task commands.

## Open questions

### Q1: Should `asdlc intent new` fetch too?

### Q2: The spec of `building-a-task` says `asdlc branch new` is not changed. Does that hold beyond that intent?
