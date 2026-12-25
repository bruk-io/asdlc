---
kind: intent
author: asdlc-loop
---
# Intent: A requirement nobody has accepted is listed as approved

## Problem

Right after `asdlc spec new guard-ignores-cd`, `asdlc requirement list` printed `guard-ignores-cd.R1 approved <one thing that must be true, checkable yes or no>`. The spec was the untouched template, uncommitted and not merged. The listing came with a warning that `asdlc document check` had findings.

In this repository a document is accepted when it is on `main`, so a requirement nobody has accepted reads here as approved.

This was seen while working in the repository, and seen again in a throwaway copy at commit b92f7cc.

## Proposed outcome

- A requirement that is not on `main` is not listed as approved.

## Affected users and systems

Whoever reads `asdlc requirement list`, a person or an agent. The `generating-a-spec` skill has Claude run it to see every requirement in force.

## Constraints

## Open questions

### Q1: Should a requirement that is not on `main` be left out of the list, or listed and shown as not accepted?

### Q2: Does the same hold for a committed spec on a branch that is not merged, and for what `asdlc requirement show` and the other listings read from documents that are not on `main`?

### Q3: What must not break?

### Q4: How will the owner judge that it worked?
