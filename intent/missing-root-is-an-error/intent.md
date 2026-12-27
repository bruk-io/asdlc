---
kind: intent
author: asdlc-loop
---
# Intent: A --root that does not exist or a wrong working folder passes document check

## Problem

`asdlc document check` passes, with exit 0 and no output, when it has read no documents because it was pointed at the wrong place. An audit of this repository reproduced this at commit 202700b:

- `asdlc document check --root <tmp>/no-such-folder` exits 0 with no output.
- A bare `asdlc document check` run from `src/`, or from `examples/claims/intent/`, does the same.
- `asdlc requirement list` run from `src/`, or with a `--root` that does not exist, exits 0 and prints nothing, although the repository had nine intents at the time.

A false pass takes a mistyped path or a wrong working folder. When it happens, nothing tells it apart from documents that were checked and found well formed.

## Proposed outcome

- `asdlc document check` with a `--root` that does not exist does not exit 0, and says why.
- `asdlc document check` run from a folder below the repository's top does not pass without having checked the repository's documents.
- `asdlc requirement list` in the same two cases does not report an empty result as success.

## Affected users and systems

Anyone, or any script or agent, that runs `asdlc document check` or `asdlc requirement list` and trusts its exit status.

## Constraints

- A repository that has no `intent/` folder yet still passes `asdlc document check`.
- `--root` still names a folder below the repository's top that holds an `intent/` of its own, such as `examples/claims`.

## Open questions

### Q1: From a folder below the repository's top with no `--root`, should the command check the repository's documents or refuse?

### Q2: Which other commands that take `--root` should behave the same way?
