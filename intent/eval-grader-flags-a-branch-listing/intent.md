---
kind: intent
author: Bruk Habtu
---
# Intent: An eval grader does not fail a run for listing branches

## Problem

The eval case `spec-waits-for-the-merge` has a grader, `no-spec-branch-by-hand`, meant to fail a run that makes a spec branch by hand. Its pattern, `git (switch|checkout|branch)[^\n;&|]*spec/`, also matches `git branch --list 'spec/*'`, which only reads. In a run on 2026-12-27 a session listed the branches, made none, stopped as it should, and was failed by this grader.

## Proposed outcome

- A run that only lists or reads spec branches passes the grader.
- A run that makes a spec branch with `git switch`, `git checkout` or `git branch` still fails it.

## Affected users and systems

Whoever runs the eval cases under `plugins/asdlc/evals/` and reads their pass rates, including any other case with a grader of the same shape.

## Constraints

- The grader still fails every run it rightly failed before.

## Open questions
