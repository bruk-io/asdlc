---
kind: plan
---
# Plan: No test notices if the guard counts main's newer files as the branch's changes

## Files that change

- tests/io/test_git.py

## Order of work

### Step 1: A test with main ahead of where the branch left it
- delivers: R1, R2

In `tests/io/test_git.py`, add a test on the `repository` fixture. It makes a branch, commits one file on it with `commit_files`, switches to `main` and commits a different file there. It asserts that `git.changed_since(repository, "main", <the branch>)` gives the branch's file and no other. Nothing under `src/` changes.

## Risks

Little: one test is added. It would prove nothing if `main` did not move, so it is run once against `{ref}..{branch}` to see it fail. The spec names no area of concern.

## Proof

- R1: with `{ref}...{branch}` changed to `{ref}..{branch}` in `changed_since`, the new test in `tests/io/test_git.py` fails.
- R2: with `src/asdlc/io/git.py` unchanged, the new test passes and `just check` exits 0.
