---
kind: intent
author: Bruk Habtu
---
# Intent: The gate takes many seconds on a long line of here-documents

## Problem

On 2026-12-26 a review timed the merge gate at 21 seconds on a line of 200,000 characters made of repeated `<<a`, both before and after pull request #586. Lines heavy in backticks took up to 6 seconds at that length.

## Proposed outcome

- The gate reads a line of that length in about a second.

## Affected users and systems

Anyone whose session runs very long commands.

## Constraints

- No command the gate refuses today is let through.

## Open questions

### Q1: What does Claude Code do with a command when a hook runs out of time?
