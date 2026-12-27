---
kind: intent
author: Bruk Habtu
---
# Intent: A push from a branch with no commits is refused in a repository without asdlc

## Problem

On 2026-12-25 a review reproduced this through the installed git `pre-push` hook. In a repository that does not use asdlc and has a `main`, with `HEAD` on a branch with no commits (after `git switch --orphan gh-pages`), `git push origin main` is refused with `Error: no branch 'gh-pages'`. `asdlc branch check` asks whether the branch exists before it leaves a repository without asdlc alone.

R2 of the accepted spec `guard-leaves-other-repositories-alone` says no push is refused there.

## Proposed outcome

- In a repository that does not use asdlc, a push is not refused because the current branch has no commits.

## Affected users and systems

People who have the `pre-push` hook that `asdlc hook new` writes in a repository that does not use asdlc.

## Constraints

- A repository that uses asdlc is judged as now.
- A branch named on the command line that does not exist is still reported.

## Open questions

### Q1: Should a repository that uses asdlc also let a push of another branch through while HEAD has no commits?
