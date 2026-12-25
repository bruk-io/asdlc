---
kind: spec
---
# Spec: No test notices if the guard counts main's newer files as the branch's changes

## Requirements

### R1: A test fails when the files a branch changed include a file only main changed after the branch left it

Replacing `{ref}...{branch}` with `{ref}..{branch}` in `changed_since` makes the test fail.

### R2: That test passes with the code that reads a branch's changes as it is

`changed_since` in `src/asdlc/io/git.py` is not edited to make it pass.

## Design

One new test in `tests/io/test_git.py`, on the `repository` fixture. It is a test in `io` because what it checks is git's own reading of a range.

The test makes a branch, commits one file on it, switches to `main` and commits a different file there. It then asserts that `git.changed_since(repository, "main", <the branch>)` gives the branch's file and no other. So `main` is ahead of where the branch left it, which the `changed_since` tests in that file do not set up: `test_changes_are_read_from_a_named_branch_not_only_the_current_one` switches back to `main` without committing to it.

No file under `src/` changes. The commands that judge or stop a branch in `src/asdlc/cli.py` read its changes through `changed_since`, so the test is on the one read they share.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The guard judges a branch as it does now. | R2, and the design: only a test is added. |

## Open questions from intent

The intent has none.

## Areas of concern
