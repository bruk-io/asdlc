---
kind: intent
author: Bruk Habtu
---
# Intent: A pull request is reviewed before it is merged

## Problem

CI says whether the checks pass and the guard says whether a branch touched only what it may. Neither says whether the change is wrong, unsafe, or different from what its spec and plan asked for.

Agents are sometimes asked to review a change before it is merged, but only by habit. Nothing requires such a review to be recorded on the pull request or to name the commit it read, and nothing written says what it should treat as serious. Version 1 of asdlc had a review on every pull request, and it was not carried over.

## Proposed outcome

- A review by an agent that did not write the change is recorded on its pull request, to be read before anyone merges it.
- The review says where the change has bugs or security problems, and where it departs from the spec and plan accepted for it.
- Each finding says how serious it is, and whoever merges can see how many serious ones there are.
- Whoever merges can tell which commit was reviewed.
- A review that did not finish never reads as a clean one.
- What counts as serious is written in the repository, where the owner can change it.

## Affected users and systems

Whoever merges: a person, or an agent a person has allowed to merge. The agents that open pull requests. The asdlc plugin and this repository.

## Constraints

- `just check` still runs without a model.

## Open questions

### Q1: Does a review have to happen on every pull request without anyone asking for it?

### Q2: Does a serious finding that nobody dealt with stop a merge?

This depends on whether work must go through a pull request at all.

### Q3: Are the pull requests that hold documents reviewed too, or only the ones that hold code?

### Q4: Is this for the asdlc repository only, or for every repository that uses asdlc?

### Q5: What may a review cost, and what does it sign in with?

### Q6: Version 1's review never approved or blocked a pull request, and a pull request could not change the rules that judged it. Do both still hold?
