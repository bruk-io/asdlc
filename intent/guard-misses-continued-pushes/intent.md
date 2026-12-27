---
kind: intent
author: Bruk Habtu
---
# Intent: A push continued onto a second line is not judged

## Problem

The guard does not see a `git push` whose line is continued with a backslash. On main on 2026-12-26, `push_folders` gave no folder for `git push origin \\`, a newline and then `spec/a`, and none for a push that ends in a backslash and a newline. So the hook before Claude's push judges nothing for them.

## Proposed outcome

- A push written over continued lines is judged as the same push written on one line.

## Affected users and systems

Anyone who relies on the guard to stop a branch from being pushed before it may be.

## Constraints

- A line that is not a push is not judged.

## Open questions

### Q1: Does the merge gate read a continued line the same way?
