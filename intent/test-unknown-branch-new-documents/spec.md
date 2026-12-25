---
kind: spec
---
# Spec: No test stops an unrecognised branch from adding new documents

## Requirements

### R1: `just check` fails when the guard lets a branch of an unrecognised name add a new document while `main` has documents

A new document is a path under `intent/` that is not on `main`, whether its intent already has documents there or not.

## Design

One unit test (new) in `tests/domain/test_guard.py` asks `rule` from `src/asdlc/domain/guard.py` about unrecognised branch names and paths that are not in that file's `ON_MAIN`, and expects `Verdict.DENY`.

It asks about names with and without a slash, such as `fix/x` and `fix-typo`, and about a new document both under an intent that `ON_MAIN` has and under one it does not have.

The level is a unit test because the refusal is a decision on plain data. `test_any_other_branch_leaves_documents_alone` stays as it is, and `src/asdlc/domain/guard.py` does not change: it already denies these paths.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The guard allows, marks and denies the same changes as now. | The design changes only `tests/domain/test_guard.py`, and no file under `src/`. |
| No existing check or test is weakened. | The design adds a test for R1 and edits none that is there. |

## Open questions from intent

## Areas of concern
