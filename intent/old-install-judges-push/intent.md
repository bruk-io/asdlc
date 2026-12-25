---
kind: intent
author: Bruk Habtu
---
# Intent: A failed install does not leave an older command judging a push

## Problem

`unaccepted-work-on-main.R11` is titled as refusing a push when the install failed. `plugins/asdlc/scripts/run-gate` refuses only when the installed command is missing or fails. When a new install fails and an older one is left in place, the older command still judges the push.

This was read from the code. It has not been reproduced.

## Proposed outcome

- After a failed install, a push is not allowed by the word of a command older than the plugin.

## Affected users and systems

Anyone with the plugin installed whose install fails, and the hook before `git push`.

## Constraints

- A session that is offline with a current install can still push.

## Open questions

### Q1: Is refusing right, or is a warning enough?
