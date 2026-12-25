---
kind: intent
author: asdlc-loop
---
# Intent: Constraints written with '*', '+' or as a numbered list are never checked against the spec

## Problem

An intent's constraints written as a list with `*`, `+` or numbers are not checked against the spec. `asdlc document check` reports nothing, even when the spec has no section `How each constraint in the intent is met`. The same constraints written with `-` are reported.

The template uses `-`, but an intent written or edited by hand can use the other forms, and the check is then skipped without a word. An audit reproduced it.

## Proposed outcome

- No constraint in an intent is skipped by `asdlc document check` without a finding because of the list marker it is written with.

## Affected users and systems

People who write or edit an intent by hand, and whoever relies on lint to show that a spec meets each constraint.

## Constraints

- Intents that write their constraints with `-` are checked as they are today.

## Open questions
