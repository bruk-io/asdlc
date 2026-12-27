---
kind: intent
author: asdlc-loop
---
# Intent: A requirement that replaces itself, or two that replace each other, passes lint

## Problem

A requirement that replaces itself, or two that replace each other, passes lint and leaves nothing in force.

Reproduced on main at 18206b0:

- `- replaces: R1` under `R1` of spec `a` gives no findings, and `a.R1` is marked as replaced by `a.R1`.
- `R1` replacing `R2` while `R2` replaces `R1` gives no findings, and both are marked as replaced.

The audit that found this also saw `asdlc document check` exit 0 and `asdlc requirement list` print nothing for the first case. A bare id means this intent's requirement, which makes the first case the plausible slip. The second is contrived.

## Proposed outcome

- A requirement that replaces itself is reported by `asdlc document check`.
- Requirements that replace each other in a cycle are reported by `asdlc document check`.
- A chain where one requirement replaces another, and a later one replaces that, still passes.

## Affected users and systems

People and agents who write specs, and whoever merges them. Lint, and what is worked out about which requirements are in force.

## Constraints

- The documents in the worked example and already on main still pass `asdlc document check`.
- Lint reads files only.

## Open questions
