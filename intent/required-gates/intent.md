---
kind: intent
author: Bruk Habtu
---
# Intent: Only checked pull requests reach main

## Problem

The README lists two things as not built yet.

"**Making CI required.** `.github/workflows/ci.yml` runs lint, the tests and the guard on every pull request, but branch protection and `CODEOWNERS` are not set up, so nothing stops a merge made outside Claude Code."

"**Commit order.** The guard judges which files a branch changed, not that a plan was committed before the code."

The first is partly out of date. Read on 2026-12-24, the repository's rules for `main` on GitHub already require the `check` job to pass. They do not require a pull request. The accepted intent `unaccepted-work-on-main` asked whether requiring one was part of that work, and its spec proposed that it was not.

## Proposed outcome

- Work reaches `main` only through a pull request, whether or not it comes from a Claude Code session.
- A pull request cannot be merged while its checks fail.
- Where a plan has to be committed before the code, a branch that committed them the other way round cannot be merged.

## Affected users and systems

- The requester, who accepts work by merging it.
- Agents working in the repository, inside Claude Code and outside it.
- The repository's settings on GitHub, its CI and the guard.

## Constraints

## Open questions

### Q1: Is this for the asdlc repository only, or for every repository that uses asdlc?

### Q2: Must a pull request be approved by someone other than whoever opened it, and if so by whom?

### Q3: What must not break?

### Q4: How will the requester judge that it worked?

### Q5: Is a branch whose name says nothing about the loop, such as a fix, held to any of this beyond its checks?
