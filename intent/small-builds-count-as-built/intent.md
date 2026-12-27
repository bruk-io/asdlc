---
kind: intent
author: Bruk Habtu
---
# Intent: A small intent's requirements show as built once its change is merged

## Problem

A small intent is built on `change/<slug>` with no tasks. `asdlc requirement list` reaches `built` only through done tasks (`_progress` in `src/asdlc/domain/requirements.py`), so its requirements stay `planned` after the change is merged.

`remote-session-task-start` is one: PR #114 built it, and R1 to R8 are listed as `planned`.

## Proposed outcome

- After its change is merged, a small intent's requirements are listed as built.

## Affected users and systems

Whoever reads `asdlc requirement list` or `intent list` to see what is left.

## Constraints

- An intent with tasks is worked out as now.
- No state is written into a file.

## Open questions

### Q1: What shows that a change built every requirement and not only part of them?
