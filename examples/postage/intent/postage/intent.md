---
kind: intent
author: The counter's manager
---
# Intent: Rebuild the parcel counter

## Problem

The parcel counter is COBOL, and its rules are only in the code.

## Proposed outcome

- A modern program prices parcels as the original does, screen by screen, and keeps the same file.

## Affected users and systems

The people at the counter. The takings report, which reads `sent.txt`.

## Constraints

- The same keys give the same screens and the same `sent.txt` as the original.
- What looks like a fault is kept until the counter's manager decides on it.

## Open questions
