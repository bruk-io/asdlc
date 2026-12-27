---
kind: intent
author: asdlc-loop
---
# Intent: No test stops an unrecognised branch from adding new documents

## Problem

A branch whose name the guard does not recognise, such as `fix/x`, may not change documents once `main` has any. No test stops such a branch from adding a new one.

An audit changed the condition for this in `rule` in `src/asdlc/domain/guard.py` to `path in on_main`, which lets an unrecognised branch add any document that is not on `main` yet, and the full suite gave 860 passed. The existing test, `test_any_other_branch_leaves_documents_alone`, asks about no path that is missing from `main`. The code is correct today: it denies any `intent/` path on such a branch when `main` has a document.

## Proposed outcome

- `just check` fails when a branch with an unrecognised name is let add a new document while `main` has documents.

## Affected users and systems

Anyone who relies on `asdlc branch check` and the guard before a push, and whoever changes `src/asdlc/domain/guard.py`.

## Constraints

- The guard allows, marks and denies the same changes as now.
- No existing check or test is weakened.

## Open questions

