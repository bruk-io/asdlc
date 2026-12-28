---
kind: intent
author: The counter's manager
---
# Intent: Rebuild the takings report

## Problem

The takings report is COBOL, and its rules are only in the code.

## Proposed outcome

- A modern program prints the same report from the same `sent.txt`.

## Affected users and systems

Whoever reads the takings, and the job that runs the report each night and looks at how it ended.

## Constraints

- The same `sent.txt` gives the same report as the original.
- What looks like a fault is kept until the counter's manager decides on it.

## Open questions
