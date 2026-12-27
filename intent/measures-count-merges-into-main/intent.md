---
kind: intent
author: asdlc-loop
---
# Intent: Pull requests merged into a branch other than main are counted as merged changes

## Problem

The measures read every closed pull request from GitHub and do not read which branch each one was merged into. A pull request merged into a branch that never reaches `main` is counted as a merged change.

In an audit of this repository, a stand-in GitHub answer for a pull request merged into a task branch raised changes merged per week to 1.0 and gave it a review time.

Some pull requests here were merged into `build/*` branches whose commits did reach `main`, so a merge into another branch is not by itself work that was lost.

## Proposed outcome

- A pull request whose work never reached `main` is not counted as a merged change.
- A pull request merged into another branch whose work did reach `main` is still counted.

## Affected users and systems

People who read the measures that are worked out from merged pull requests.

## Constraints

## Open questions

### Q1: In a stack that does reach `main`, a pull request's own merge commit is not on `main`'s first-parent line, so its files are not known and, from reading the code, the measure of merged changes matching their plan would skip that intent. Is that part of this intent?
