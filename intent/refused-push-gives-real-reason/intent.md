---
kind: intent
author: asdlc-loop
---
# Intent: A push the remote refuses for its own rules is reported as another start having claimed the task

## Problem

When the remote refuses the push that `asdlc task start` makes, for a rule of its own, the command says that another start claimed the task first. No other start exists.

An audit reproduced this with a rejecting pre-receive hook on the remote. The command exited 1 and said `another start claimed claims/01-endpoint first, and the remote refused this one's push. It has no pull request yet`. The remote's own reason was echoed just above, but the final diagnosis is false, and it comes back on every retry.

## Proposed outcome

- A push the remote refuses for its own rules is reported as refused by the remote, not as claimed by another start.
- A start that did lose to another start still says so.

## Affected users and systems

People and agents who run `asdlc task start` against a remote that has rules on what may be pushed.

## Constraints

- A start whose push claims nothing still does not count as started.

## Open questions
