---
kind: intent
author: Bruk Habtu
---
# Intent: asdlc plan new keeps a small change on its change branch

## Problem

A small intent is built on `change/<slug>` with its plan as the first commit. Run on that branch, `asdlc plan new <slug>` switches to a new `plan/<slug>` branch. Two agent builds hit this on 2026-12-25 and moved the work back by hand.

## Proposed outcome

- On `change/<slug>`, the plan is written without leaving that branch.

## Affected users and systems

Anyone building a small intent.

## Constraints

- Anywhere else, a plan still starts its own branch.

## Open questions
