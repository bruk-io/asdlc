---
kind: intent
author: asdlc-loop
---
# Intent: First-pass CI picks the parent when two commits share a committer second

## Problem

When a commit and its parent have the same committer second, first-pass CI judges the parent in place of the head. The parent may have no check runs, and the pull request then drops out of the measure with nothing said.

An audit reproduced this at 202700b against this repository's GitHub data, read only. On pull request #114, commits 25ac9cd8 and 1b88579e were both committed at 2026-12-03T02:34:15Z, and the timeline lists the parent first. 25ac9cd8 has no check runs. The head, 1b88579e, has a successful `check` run. `asdlc measure list` showed first-pass-ci as 80% over 35, and `asdlc measure show` had no #114. Judging the head of #114 gives 81% over 36 (29 of 36).

## Proposed outcome

- When commits of a pull request share a committer second, first-pass CI judges the one that was the head when the pull request was first ready.
- Pull request #114 of this repository counts in first-pass CI.

## Affected users and systems

Anyone who reads first-pass CI from `asdlc measure list` or `asdlc measure show`.

## Constraints

- A build whose commits have different committer times is judged on the same commit as today.
- A commit made after the pull request was first ready is not the one judged.

## Open questions
