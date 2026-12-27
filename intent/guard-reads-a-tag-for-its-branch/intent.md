---
kind: intent
author: Bruk Habtu
---
# Intent: A tag named like a branch is judged in the branch's place

## Problem

`sent` in `src/asdlc/domain/guard.py` (pull request #598) works out which refs a push sends. For a bare push, `--all`, `--mirror`, `:` and matching pushes it names the source by the short branch name. When a tag has the same name as a branch, git reads the short name as the tag, so the diff would look at the tag's commit and not the branch's. A review on 2026-12-26 reproduced this with a tag and a branch both named `spec/x`. Nothing calls `sent` yet: step 06 of `guard-judges-what-is-pushed` will.

## Proposed outcome

- A push of a branch is judged by the branch's commits, whatever tags there are.

## Affected users and systems

Anyone who relies on the guard, in a repository with a tag named like a branch.

## Constraints

- What is judged for a push of a tag does not change.

## Open questions

### Q1: Should this be closed inside step 06, before the hook starts to use `sent`?
