---
kind: intent
author: asdlc-loop
---
# Intent: The new commands ignore a nested --root and write to the top-level intent folder

## Problem

The commands that make a new document accept a `--root` below the repository's top and then write to the repository's top-level `intent/` anyway. An audit of this repository reproduced this at commit 202700b, in a fresh clone with a local `main`:

- `asdlc intent new zz-probe --author x --root examples/claims` printed `intent/zz-probe/intent.md` and exited 0.
- `git status` showed `intent/zz-probe/` untracked at the top of the repository, and the checkout was now on the branch `intent/zz-probe`.
- `asdlc document check zz-probe --root examples/claims` then exited 3 with no such intent.

`spec new`, `plan new` and `task new` go through the same code path. This was read in the code and not run.

## Proposed outcome

- A new command given a `--root` below the repository's top never writes a document outside that root while reporting success.
- A new command that does not accept such a `--root` refuses it, says why, and leaves the checkout, its branch and its files as they were.

## Affected users and systems

Anyone who runs `asdlc intent new`, `spec new`, `plan new` or `task new` with a `--root` below the repository's top, as with the worked example at `examples/claims`.

## Constraints

- The new commands work as they do today at the repository's top.
- `asdlc task list` and `task show` still read the documents under a `--root` below the top, and `task start` and `task stop` still refuse one.

## Open questions

### Q1: Should the new commands write under a nested `--root`, or refuse it?
