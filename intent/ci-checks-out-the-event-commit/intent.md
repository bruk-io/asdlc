---
kind: intent
author: asdlc-loop
---
# Intent: CI checks out the branch by name, so a result can be recorded on a commit it never tested

## Problem

`.github/workflows/ci.yml` checks out the branch by name (`ref: ${{ github.head_ref || github.ref_name }}`), while GitHub records the run against the head commit of the event. When a push lands before the checkout, or a failed job is run again after the branch has moved, the run tests the newer tip and reports the result on the older commit.

First-pass CI in `asdlc measure` reads the earliest run of each check on a pull request's first ready commit, so it would take the result of a run whose checkout came after a push. A run made again later is not counted there. The newer commit gets its own run, so only the older commit's record is wrong.

This comes from reading the workflow and has not been observed. An audit of this repository compared 60 pull request run logs, and the commit checked out matched the run's head commit each time.

## Proposed outcome

- A CI result recorded on a commit is from testing that commit, also when the branch has moved since the event.

## Affected users and systems

The CI workflow of this repository, the people who read its results on a pull request, and the first-pass CI measure.

## Constraints

- `asdlc branch check` still runs in CI on a pull request, judging the pull request's branch.
- The checkout keeps the full history that the guard and the tests use.

## Open questions
