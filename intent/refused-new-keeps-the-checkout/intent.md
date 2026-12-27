---
kind: intent
author: asdlc-loop
---
# Intent: intent new and task new move the checkout and then refuse an existing document

## Problem

`asdlc intent new`, `spec new` and `task new` switch to the document's branch, creating it if need be, before they decide whether to refuse. From `main`, `asdlc intent new capture-intent` exited 1 with `intent/capture-intent/intent.md already exists` and left the checkout on `intent/capture-intent`. `asdlc task new capture-intent/zz-x --step 99` exited 2 because 99 is not a step of the plan and left the checkout on `tasks/capture-intent`. No work is lost: the cost is an unwanted branch and a moved checkout.

`plan new` goes through the same path but was not run.

The open intent `skills-can-revise-a-document` also asks that `spec new` and `plan new` leave the checkout where it was when the document exists. This one covers `intent new`, `task new` and refusals for other reasons as well.

## Proposed outcome

- When one of the `new` commands refuses, the checkout is on the branch it was on before.
- A refused `new` command leaves no branch that it made.

## Affected users and systems

People and agents who run `asdlc intent new`, `spec new`, `plan new` and `task new`. `src/asdlc/cli.py`.

## Constraints

- A `new` command that succeeds still ends on the document's branch with the document written.
- A refusal keeps its exit status and says why.

## Open questions
