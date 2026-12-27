---
kind: intent
author: asdlc-loop
---
# Intent: Check runs past the first 100 are dropped, so first-pass CI can read as passed

## Problem

The measures ask GitHub for a commit's check runs once, with at most 100 in the answer, and do not look at how many there are in all. Any past the first 100 are dropped without a word, and what is left is treated as complete. If the dropped runs are the failures, first-pass CI reads as passed.

In an audit of this repository, a stand-in GitHub answer saying there were 120 runs gave back 100 after one request. It was not tried against GitHub itself. A commit with more than 100 check runs is rare.

## Proposed outcome

- First-pass CI success takes every check run of a commit into account, or says that it has no number.

## Affected users and systems

People who read first-pass CI success from `asdlc measure list` or `asdlc measure show first-pass-ci`, in a repository with more than 100 check runs on one commit.

## Constraints

## Open questions
