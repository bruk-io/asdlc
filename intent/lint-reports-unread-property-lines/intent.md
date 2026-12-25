---
kind: intent
author: asdlc-loop
---
# Intent: A misplaced or mistyped replaces line is silently ignored

## Problem

A `- replaces:` line that is misplaced or mistyped is silently ignored, so the old requirement stays in force and `asdlc document check` reports nothing.

Reproduced on main at 18206b0, with a spec `a` holding `R1` and a spec `b` meant to replace it. Each of these gives no findings, and `a.R1` is not marked as replaced:

- `- replaces:a.R1`, with no space after the colon
- `- Replaces: a.R1`
- `* replaces: a.R1`
- `- replaces: a.R1` written after a detail paragraph under the heading

With `- replaces: a.R1` on the line under the heading, `a.R1` is replaced by `b.R1` as meant.

The spec skill says to put the line under the heading, so each of these is a slip in authoring, but nothing reports it.

## Proposed outcome

- Each of the four lines above either takes effect or is reported by `asdlc document check`, naming the document.
- A correctly written `- replaces:` line under its heading still takes effect and is not reported.

## Affected users and systems

People and agents who write specs, and whoever merges them. The documents' parser and lint, and what is worked out from them about which requirements are in force.

## Constraints

- The documents in the worked example and already on main still pass `asdlc document check`.
- A line inside a code fence is still text, not a property.

## Open questions

### Q1: Does this cover the other properties too (`answer`, `owner`, `delivers`, `intent`), or only `replaces`?

### Q2: Should a mistyped line be accepted as meant, or only reported?
