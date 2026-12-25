---
kind: intent
author: asdlc-loop
---
# Intent: Changes merged per week divides by the span between the first and last merge, not the period asked about

## Problem

`asdlc measure list` works out changes merged per week by dividing the number of merges by the time between the first and the last of them, taken as at least one week. The length of the period asked about does not enter into it.

In an audit of this repository, ten merges within seconds on 2026-01-05, asked for with `--since 2026-01-01`, gave 10.0 a week.

It misleads when there is quiet time before or after the merges, or a narrow burst inside a `--since` window. On this repository it made little difference at the time of the audit, because merges were recent.

## Proposed outcome

- With `--since`, quiet time inside the period asked about lowers the number of changes merged per week.

## Affected users and systems

People who read changes merged per week from `asdlc measure list`, and check it against the merges `asdlc measure show merged-per-week` lists.

## Constraints

## Open questions

### Q1: When no `--since` is given, when does the period start?

### Q2: When does the period end?

### Q3: What is the shortest period a weekly number is worked out over?
