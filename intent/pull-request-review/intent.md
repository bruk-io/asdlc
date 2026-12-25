---
kind: intent
author: Bruk Habtu
---
# Intent: A pull request is reviewed before a person merges it

## Problem

Nothing reviews a pull request here. CI says whether the checks pass and the guard says whether a branch touched only what it may. Neither says whether the change is wrong, unsafe, or different from what its spec and plan asked for, so the person who merges has to find that alone.

There is no written statement of what a reviewer should treat as serious. Version 1 of asdlc had a review, and it was not carried over.

## Proposed outcome

- A pull request in this repository can be reviewed, before a person merges it, by an agent that did not write the change.
- The review says where the change has bugs or security problems, and where it departs from the spec and plan accepted for it.
- Each finding says how serious it is, and the person can see how many serious ones there are.
- The person can tell which commit was reviewed.
- A review that did not finish never reads as a clean one.
- What counts as serious is written in the repository, where the person can change it.

## Affected users and systems

The person who merges. The agents that open pull requests. The asdlc plugin and this repository.

## Constraints

- No new paid service and no new secret.
- A review never approves or merges a pull request.
- A pull request cannot change the rules that judge it.
- `just check` still runs without a model.

## Open questions

### Q1: Does a review have to happen on every pull request without anyone asking for it?

### Q2: Does a serious finding that nobody dealt with stop a merge?

### Q3: Are the pull requests that hold documents reviewed too, or only the ones that hold code?
