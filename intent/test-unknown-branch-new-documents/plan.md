---
kind: plan
---
# Plan: No test stops an unrecognised branch from adding new documents

## Files that change

- tests/domain/test_guard.py

## Order of work

### Step 1: Test that an unrecognised branch cannot add a new document
- delivers: R1

In `tests/domain/test_guard.py`, after `test_any_other_branch_leaves_documents_alone`, add `test_any_other_branch_cannot_add_a_new_document`, parametrized over the branches `fix/x` and `fix-typo` and over two paths that are not in `ON_MAIN`: `intent/claims/closed.md`, under an intent `ON_MAIN` has, and `intent/new/intent.md`, under one it does not have. Each asks `verdict` and expects `Verdict.DENY`. Leave the existing tests and `src/asdlc/domain/guard.py` as they are.

## Risks

The guard does not change, so the one risk is a test that passes whatever the guard does. The proof below rules that out.

## Proof

- R1: `just check` passes with the new test. With the last condition of `rule` in `src/asdlc/domain/guard.py` changed for a moment to `if path in on_main:`, `uv run pytest tests/domain/test_guard.py` fails in `test_any_other_branch_cannot_add_a_new_document`.
