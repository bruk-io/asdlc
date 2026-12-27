---
kind: intent
author: asdlc-loop
---
# Intent: Commit-based measures print wrong numbers in a shallow clone with no warning

## Problem

In a shallow clone, the measures worked out from commits print wrong numbers, and nothing warns that they are wrong.

An audit compared a full clone at 202700b with a `--depth 1` clone whose local main was fc08b1a. In the shallow clone:

- time-to-intent went from 1.1m to `-`, with the note "no intent with a recorded start"
- intent-churn went from 1 to 0
- intent-to-spec went from 13.3m to 0s
- spec-rework went from 6 to 0
- CLAUDE.md changes went from 14 to 1

The two clones were not at exactly the same commit. The audit judged that a gap of a few commits cannot explain differences of this size. It found no check for a shallow clone in `src`, and no stated limit in the README or the intent documents.

## Proposed outcome

- In a shallow clone, no measure shows a value worked out from a history that is cut off, as if it were complete.
- A person who runs the measures in a shallow clone can tell from the output that the clone is why.

## Affected users and systems

Anyone who runs `asdlc measure` in a shallow clone.

## Constraints

- In a full clone, every measure has the same value as today.
- A measure that does not depend on the commit history still has its value in a shallow clone.

## Open questions

### Q1: Is each affected value to be shown as missing, or is the history to be completed first?

### Q2: Which measures depend on the commit history, including whether diff-matches-plan does?
