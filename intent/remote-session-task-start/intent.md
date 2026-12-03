---
kind: intent
author: Bruk Habtu
---
# Intent: Start a task from a Claude Code remote session

## Problem

"asdlc can't start a task from any Claude Code remote session today."

The requester's suggestion: "Having it call `gh api` REST routes would fix that for everyone."

## Proposed outcome

- `asdlc task start` starts a task from a Claude Code remote session.

## Affected users and systems

- Anyone who starts a task with asdlc from a Claude Code remote session.
- `asdlc task start`.

## Constraints

## Open questions

### Q1: Besides `asdlc task start`, which commands that list or open pull requests are in scope?

### Q2: Is marking a pull request ready for review in scope?

Only the tests call it today. GitHub's REST API has no route that marks a pull request ready or turns it back into a draft.

### Q3: What must not break?

### Q4: How will the requester judge that it worked?
