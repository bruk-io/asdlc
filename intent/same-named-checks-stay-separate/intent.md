---
kind: intent
author: asdlc-loop
---
# Intent: Check runs with the same name from different workflows are merged, hiding a failure

## Problem

First-pass CI success keeps only the earliest check run of each name, so that a re-run does not replace the first result. Two different checks that share a name look the same as a re-run, so only one of them counts and a failure in the other is hidden.

In an audit of this repository, two runs named `check` on the first ready commit, the earlier one passed and the later one failed, gave a first-pass CI success of 100%.

This repository's workflow runs on push only on `main`, so it is not affected. A repository that triggers on both push and pull request, or reuses job names, would be.

## Proposed outcome

- A failed check counts against first-pass CI success even when another workflow has a check of the same name that passed.
- A re-run of a check still does not replace its first result.

## Affected users and systems

People who read first-pass CI success in a repository where two checks share a name.

## Constraints

## Open questions

### Q1: When one workflow is triggered by both push and pull request, do its two runs of a check count as two checks or as one?
