---
kind: spec
---
# Spec: A plan need not deliver a requirement that has been replaced

## Requirements

### R1: The plan skill puts every requirement of the spec that is in force on a step's `- delivers:` line
- replaces: generate-plan.R6

A requirement is "in force" when `asdlc requirement list`, run without `--all`, lists it. A requirement that a later spec replaced or retired is not, and neither is one of a closed intent. This ends `generate-plan.R6`, which asks for every requirement in the spec.

### R2: `asdlc document check` does not report `no step delivers` for a requirement that is not in force

### R3: `asdlc document check` reports `no step delivers` for a requirement in force that no step of its spec's plan delivers

### R4: A plan or task that still names a requirement no longer in force is not reported for naming it

Plans and tasks accepted before a requirement was replaced keep passing as they are.

### R5: The plan skill's proof names, for each requirement of the spec that is in force, the check that will show it is met
- replaces: generate-plan.R8

"In force" is as in R1. A requirement that has ended needs no proof. This ends `generate-plan.R8`, which asks for proof of every requirement in the spec.

## Design

- `src/asdlc/domain/lint.py`: the loop over `plans` that reports `no step delivers <id>` skips a requirement whose `standing` is not `Standing.IN_FORCE` (R2, R3). `lint` already holds that in `known`, which `requirements()` in `src/asdlc/domain/requirements.py` works out from every spec, so nothing is read that is not read now.
- The `delivers` rule in the same file asks only that a named requirement is in some spec. It does not change (R4).
- The other `coverage` finding, `no task was cut from <step>`, does not change.
- `plugins/asdlc/skills/generating-a-plan/SKILL.md`: the line that asks every requirement in the spec to be on a `- delivers:` line, and the line in the check step that says the same, ask for every requirement in force (R1). Its line on proof asks for a check for each requirement in force (R5).
- `tests/domain/test_lint.py`: unit tests for a replaced, a retired and a closed intent's requirement left out of a plan, one in force left out, and one no longer in force still named (R2, R3, R4).

Retired requirements are skipped as well as replaced ones. The intent's title and problem speak of replaced ones, and its outcome asks only for those "still in force", which `requirement list` does not count a retired one as.

The check reads the files it is given. So on a branch that adds the spec that replaces a requirement, the older plan may already leave that requirement out.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A requirement that is in force and delivered by no step is still reported. | R3 |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: The plan skill's proof still covers requirements that have ended
- owner: Bruk Habtu

`generate-plan.R8` asks a plan's proof to name a check for each requirement in the spec, whether or not it is in force. A revised plan that drops a replaced requirement from its proof does not meet R8. A requirement that has ended may have no check that can pass. The intent asks only about what the check reports, so this spec leaves R8 in force. Proposed: end it with a requirement that asks for proof of each requirement in force, either by adding that here or in a later intent.

Decided 2026-12-25 by an agent in the owner's place: add it here, as R5. A revised plan that drops an ended requirement is then not held to proving it, and every requirement in force still needs proof. Not taken: leaving `generate-plan.R8` for a later intent, which would keep a requirement that refuses an ordinary plan revision.
