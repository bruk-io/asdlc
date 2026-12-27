---
kind: intent
author: asdlc-loop
---
# Intent: The spec and plan skills claim to revise a document but their command fails on an existing one

## Problem

The descriptions of the `generating-a-spec` and `generating-a-plan` skills say to load them before "writing, drafting or revising" the document. The only command either skill gives to get onto the document is `asdlc spec new <slug>` or `asdlc plan new <slug>`, and it fails when the document already exists. Neither skill gives another way to revise one. `generating-tasks` says to change a plan on `plan/<slug>`.

An audit reproduced this for a plan:

- With `plan.md` merged and a local `plan/demo` branch left over, `plan new demo` switched to the old branch and failed with "intent/demo/plan.md already exists".
- With no local branch, it created `plan/demo`, switched to it and failed the same way, leaving the checkout there.
- Running it again on a draft's own branch also fails.

`spec new` goes through the same code, which by reading is unchanged at `18206b0`. It was not reproduced separately. `asdlc branch new plan/demo` followed by an edit works, but the skills do not mention it.

## Proposed outcome

- Someone who asks for an accepted spec or plan to be revised, with the skill loaded, gets the change on a branch of its own as a pull request.
- Someone who asks for a draft spec or plan to be revised gets the change on the draft's branch.
- `asdlc spec new` or `asdlc plan new` for a document that already exists leaves the checkout on the branch it was on.

## Affected users and systems

Anyone with the plugin whose agent revises a spec or a plan. The `generating-a-spec` and `generating-a-plan` skills, and the `asdlc spec new` and `asdlc plan new` commands.

## Constraints

- A first spec or plan is started as it is now.
- `asdlc spec new` and `asdlc plan new` never overwrite a document that exists.

## Open questions

### Q1: Should a merged local branch left over from the first version be removed, reused or refused when a document is revised?

### Q2: Does the same apply to a task's own plan, started with `asdlc plan new <slug>/<task>`?
