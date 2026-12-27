---
kind: intent
author: asdlc-loop
---
# Intent: Tasks that depend on each other in a cycle pass lint

## Problem

Tasks that depend on each other in a cycle pass lint.

Reproduced on main at 18206b0: with task `01-a` depending on `02-b` and `02-b` depending on `01-a`, lint gives no findings. The audit that found this also saw `asdlc document check` exit 0 with no output, and `asdlc task list` show both tasks as `waiting`.

A task waits until each task it depends on has its branch merged, so neither task in a cycle can become ready. A task that depends on itself is already reported.

## Proposed outcome

- Tasks that depend on each other in a cycle, of two tasks or more, are reported by `asdlc document check`.
- The report says which tasks make up the cycle.
- Tasks whose dependencies have no cycle still pass.

## Affected users and systems

People and agents who cut tasks, whoever merges them, and whoever waits for a task to become ready. Lint.

## Constraints

- The documents in the worked example and already on main still pass `asdlc document check`.
- Lint reads files only.

## Open questions
