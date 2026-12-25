---
kind: spec
---
# Spec: A requirement that replaces itself, or two that replace each other, passes lint

## Requirements

### R1: `asdlc document check` reports a requirement that replaces itself

It exits 1, both bare and when given the intent's slug. The line may name the requirement bare, as `R1`, or in full, as `<intent>.R1`.

### R2: `asdlc document check` reports requirements that replace each other in a cycle

Cycles of two requirements or more, however long, within one spec or across several. It exits 1, bare and when given the slug of any intent with a requirement in the cycle. The report names the requirements in the cycle and no other requirement.

### R3: A chain of replacements with no cycle gets no finding about a cycle

A chain is one requirement replacing another, and a later one replacing that, however long.

## Design

`lint` in `src/asdlc/domain/lint.py` already works out every requirement, and each one carries the full id of the requirement it replaces, if any. It gains one more check, a pure function over those: from each requirement, follow what it replaces until the chain ends or comes back to a requirement already passed. Coming back is a cycle. A requirement replaces at most one other, so no two cycles share a requirement, and each cycle is found once.

A cycle of one is a requirement that replaces itself. It gets its own wording.

The finding has the rule `replaces`, and its message lists the cycle's requirements. It is put on the `spec.md` of each intent with a requirement in the cycle, once for each such spec, so that `asdlc document check <slug>` shows it for each of them with no change to `about`.

A requirement outside a cycle that replaces one inside it is not named by this check. It is already reported, because the requirement it names is then replaced twice.

What is worked out about which requirements are in force does not change (C1), and neither does the guard.

The tests are unit tests on plain data in `tests/domain/test_lint.py`: a requirement that replaces itself, bare and in full, a cycle of two in one spec, a longer one across specs, two separate cycles, a requirement that only replaces one in a cycle, and a chain with no cycle.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The documents in the worked example and already on main still pass `asdlc document check`. | R3: only a real cycle is a new finding. The check is run on the worked example and on this repository's documents when the work is built. |
| Lint reads files only. | The design: the check uses only the documents `lint` is already given, with no git and no GitHub. |

## Open questions from intent

## Areas of concern

### C1: Requirements in a cycle still read as replaced
- owner: Bruk Habtu

The intent's problem is that a cycle "leaves nothing in force", and its proposed outcome is that `asdlc document check` reports it. This spec reports it and leaves `asdlc requirement list` as it is, so until the documents are corrected the requirements in the cycle are still left out of what is in force. The other choice is to read them as in force, which means deciding what a `replaces` line in a cycle means. The proposal is to report only.

Decided 2026-12-25 by an agent in the owner's place: report only. Lint exits 1 for a cycle, so it cannot pass unseen, and what `replaces` means stays as it is. Option not taken: read the requirements in a cycle as in force.
