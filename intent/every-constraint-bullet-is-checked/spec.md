---
kind: spec
---
# Spec: Constraints written with '*', '+' or as a numbered list are never checked against the spec

## Requirements

### R1: `asdlc document check` reports a constraint written with `*` that has no row in the spec

The finding is the `constraints` one a `-` constraint gets today, and it is reported also when the spec has no `How each constraint in the intent is met` section.

### R2: `asdlc document check` reports a constraint written with `+` that has no row in the spec

### R3: `asdlc document check` reports a constraint written as a numbered item that has no row in the spec

A numbered item is digits followed by `.` or `)` and a space, as in `1. ` or `2) `.

### R4: A row holding a constraint's text without its list marker satisfies `asdlc document check`, whichever of those markers it was written with

### R5: An intent whose constraints are all written with `-` gets the same findings as it does today

### R6: A `* * *` line under `## Constraints` is not reported as a constraint

It is a Markdown thematic break, not a list item, though it starts with `* `.

## Design

`bullets` in `src/asdlc/domain/documents.py` takes only lines that start with `- `. `check` in `src/asdlc/domain/lint.py` reads the intent's constraints through it, so an item with any other marker is never compared with the spec's table.

- `src/asdlc/domain/documents.py` gets a function for the constraints' list items. It reads `- `, `* `, `+ ` and numbered items that start a line, and joins an indented line to the item above it, as `bullets` does.
- A thematic break written with `*` is not an item (R6). A line starting `- ` is read as it is today, whatever follows.
- The markers read for the first time are not read inside a code fence, so a fenced example in an intent written with `-` brings no new finding. A `- ` line inside a fence is read as it is today.
- `src/asdlc/domain/lint.py` uses that function for `## Constraints`. `filled` still drops a template's `<placeholder>`.
- `bullets` itself does not change. It also reads a plan's `## Files that change`, in `src/asdlc/domain/documents.py` and `src/asdlc/cli.py`, which the intent does not cover.
- Tests go in `tests/domain/test_documents.py` for the reading and `tests/domain/test_lint.py` for the findings.

No requirement in force is ended. `generate-spec.R6`, that every constraint in the intent has a row that says what meets it, stays and is what this makes lint hold to.

On `main` at the time of writing, no line under an intent's `## Constraints` starts with `*`, `+` or a number.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Intents that write their constraints with `-` are checked as they are today. | R5, for an intent whose list items are all `-`. For one that mixes `-` with other markers, see C1. |

## Open questions from intent

## Areas of concern

### C1: An intent that mixes `-` with another marker cannot both be checked as today and have no constraint skipped
- owner: asdlc-loop

Today such an intent has only its `- ` items checked. The outcome says no constraint is skipped because of its marker, so its `*`, `+` and numbered items have to be read, and its spec may get a finding it does not get now. The constraint says intents that write their constraints with `-` are checked as they are today. It is not said whether a mixed intent is one of those.

Proposed: read every item in a mixed intent (R1 to R3), and take the constraint to mean intents that use `-` alone (R5).

Decided 2026-12-25 by an agent in the owner's place: read every item in a mixed intent (R1 to R3), and take the constraint to mean intents that use `-` alone (R5). This only makes lint check more. Option not taken: check only the `-` items of a mixed intent, which would skip the others in silence.
