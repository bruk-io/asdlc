---
kind: intent
author: Bruk Habtu
---
# Intent: A git status that fails is not read as a clean checkout

## Problem

`uncommitted` in `src/asdlc/io/git.py` treats a `git status` that fails as no output. With `status.showUntrackedFiles=bogus` in the repository's config, it reports nothing uncommitted while untracked files are present. So `task start` and `task stop` carry on as if the checkout were clean. An agent reviewing #309 reported this.

## Proposed outcome

- When git cannot say what is uncommitted, the command refuses and says why.

## Affected users and systems

Anyone running `asdlc task start` or `asdlc task stop`.

## Constraints

- A clean checkout still starts and stops as now.

## Open questions
