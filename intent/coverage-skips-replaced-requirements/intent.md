---
kind: intent
author: Bruk Habtu
---
# Intent: A plan need not deliver a requirement that has been replaced

## Problem

`guard-ignores-cd.R6` was replaced by a later spec. `asdlc requirement list` leaves it out, but `asdlc document check` still reports `no step delivers guard-ignores-cd.R6` when the plan drops it. Seen on the pull request that revises that plan (#272).

So an accepted plan can only be revised by claiming to deliver a requirement that has ended.

## Proposed outcome

- A plan passes the check when it delivers every requirement of its spec that is still in force.

## Affected users and systems

Anyone revising a plan after a later spec replaced one of its requirements.

## Constraints

- A requirement that is in force and delivered by no step is still reported.

## Open questions
