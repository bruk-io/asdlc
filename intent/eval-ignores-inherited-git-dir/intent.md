---
kind: intent
author: asdlc-loop
---
# Intent: An inherited GIT_DIR makes an eval copy commit in the person's repository

## Problem

An eval run is meant to work in a copy of its own. When `GIT_DIR` is set in the environment, the git commands that make the copy work on the person's repository instead.

What was reproduced: in a throwaway repository, with `GIT_DIR` set to its `.git`, making a copy reported success. `main` moved from the commit `two` then `one` to `The configuration under test` then `one`, the index showed the file as modified, and the copy got no `.git` of its own. Uncommitted content in the work tree was untouched. The reproduction was run at commit 202700b.

The lost commit should still be in the reflog. That was not checked.

Accepted requirement R12 of `measuring-asdlc` says `asdlc eval start` changes nothing in the person's checkout and pushes nothing.

The trigger is narrow: `GIT_DIR` has to be in the environment. How a `!` git alias in a linked worktree sets it was not tested.

## Proposed outcome

- With `GIT_DIR` set in the environment, an eval run leaves the person's branches, index and work tree as they were.
- With `GIT_DIR` set in the environment, the copy is a repository of its own.

## Affected users and systems

People who run evals from an environment that sets git's variables. `asdlc eval start` and `asdlc eval new`, which read and copy the person's repository.

## Constraints

- An eval run changes nothing in the person's checkout and pushes nothing.
- A copy still has no remote and holds nothing later than the case's starting commit.

## Open questions

### Q1: Which other git variables inherited from the environment, such as `GIT_WORK_TREE` or `GIT_INDEX_FILE`, have the same effect? Only `GIT_DIR` was tried.

### Q2: Do other `asdlc` commands go wrong with these variables set? Only the eval copy was tried.
