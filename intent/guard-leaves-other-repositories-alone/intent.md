---
kind: intent
author: Bruk Habtu
---
# Intent: The push guard leaves a repository that does not use asdlc alone

## Problem

The plugin is installed for the person, so its hook before `git push` runs in every repository. `_guard_hook` in `src/asdlc/cli.py` stops only when there is no repository or no main. It does not ask whether main holds any asdlc document. So in a repository that does not use asdlc, a push of a branch named `spec/<slug>` or `task/<slug>/<task>` is judged against documents that are not there.

This was read from the code. It has not been reproduced.

## Proposed outcome

- A push in a repository that does not use asdlc is never refused by asdlc.

## Affected users and systems

Anyone with the plugin who also works in other repositories.

## Constraints

- A repository that uses asdlc is guarded as now.

## Open questions

### Q1: What shows that a repository uses asdlc before its first intent is on main?
