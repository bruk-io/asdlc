---
kind: intent
author: Bruk Habtu
---
# Intent: Constraints read code fences the way the rest of a document does

## Problem

On 2026-12-25, a `*` constraint line that follows an inner three-backtick line, inside a four-backtick code fence, was read as a constraint, so lint can report a line that is only part of an example. `constraint_items` in `src/asdlc/domain/documents.py` reads fences its own way, with `_FENCE`. The accepted spec of `every-constraint-bullet-is-checked` says `*`, `+` and numbered markers are not read inside a code fence. The spec of `other-code-fences-hide-examples` covers headings and does not cover this reader.

A `- ` line inside a fence is read as a constraint too, inside any fence. That spec keeps this on purpose: its design says such a line is read as it is today, and its R5 says an intent whose constraints are all written with `-` gets the findings it got before.

## Proposed outcome

- A line inside a code fence is not read as a constraint, whatever the fence is made of and however long it is.

## Affected users and systems

Anyone whose intent shows an example in a code fence under its constraints.

## Constraints

- A constraint outside every fence is still read.

## Open questions

### Q1: Does the outcome take in `- ` lines inside a fence, which the accepted spec of `every-constraint-bullet-is-checked` says are still read?
