---
kind: intent
author: asdlc-loop
---
# Intent: A check whose last output line exceeds its share of the comment shows no output at all

## Problem

When the last line a check printed is longer than that check's share of the pull request comment, the comment shows none of its output, only a count of lines cut.

An audit reproduced it: an output of a short line followed by one line of 70000 characters, fitted to 50000, became `[2 lines cut]` and nothing else. It takes a final line of tens of thousands of characters, or less when several checks share the room.

R13 of the building-a-task spec says the comment holds what each check printed.

## Proposed outcome

- A check that printed something shows part of its output in the comment, however long its last line is.
- The comment says when output was cut.

## Affected users and systems

Whoever reads the comment `asdlc task stop` adds to a task's pull request.

## Constraints

- The comment still fits the room it has.

## Open questions
