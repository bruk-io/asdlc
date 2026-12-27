---
kind: intent
author: Bruk Habtu
---
# Intent: A policy list or spec that is not UTF-8 ends in a Python traceback

## Problem

A file that is not UTF-8 ends these commands in a `UnicodeDecodeError` traceback, with exit status 1:

- `asdlc policy list`, when `.asdlc/policies.md` is not UTF-8
- `asdlc document check`, when `.asdlc/policies.md` is not UTF-8
- `asdlc spec set <slug>`, when the intent's `spec.md` or `.asdlc/policies.md` is not UTF-8

All were reproduced with a file holding the byte `0xff`: the first two on `main`, and `spec set` on the branch of pull request #220, where the command is added.

A `.md` file under `intent/` that `asdlc document check` cannot read is a separate intent, `unreadable-document-gives-a-finding` (#226).

## Proposed outcome

- None of these commands ends in a traceback because a file is not UTF-8.
- The message names the path of the file that could not be read.
- A `spec set` that is refused for this leaves the spec as it was.

## Affected users and systems

People and agents who run `asdlc policy list`, `asdlc document check` and `asdlc spec set` on a repository.

## Constraints

- Files that are UTF-8 are read as they are today.

## Open questions

### Q1: What exit status does a file that cannot be decoded give?
