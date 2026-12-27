---
kind: intent
author: asdlc-loop
---
# Intent: Unfilled template placeholders pass lint and become requirements in force

## Problem

A spec that still holds its template's placeholders passes lint, and they are listed as requirements. On b49325c, with an intent that has no open questions and no constraints, and a `spec.md` that is the spec template with `policies: []`:

- `asdlc document check` printed nothing and exited 0.
- `asdlc requirement list` printed `demo.R1	approved	<one thing that must be true, checkable yes or no>`.

The skills that write documents say to replace every `<placeholder>`, and a person has to merge the pull request, so it takes both missing it. The spec of `generate-tasks` already records that a placeholder left in a task's body is not a finding.

## Proposed outcome

- `asdlc document check` reports a document whose title, item title or property value is still a template's placeholder.

## Affected users and systems

People and agents who write documents, the people who merge them, and whatever reads the requirements in force.

## Constraints

- A title or value that only contains angle brackets as part of its text, such as `intent/<slug>`, is not reported.
- The documents now on main still pass `asdlc document check`.

## Open questions

### Q1: Should a placeholder left in the text of a body, such as a task's, be reported too?
