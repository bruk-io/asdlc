---
kind: intent
author: Bruk Habtu
---
# Intent: Someone new can start using asdlc and read its measures

## Problem

Someone new to asdlc can install it with one command, but cannot easily tell what to do next or read what it measures.

- The README is a reference. It has no path from installing to a first change and a first measurement.
- In a new repository with no GitHub remote, `asdlc measure list` prints rows with no value, many saying `GitHub did not answer`, which reads as if something is broken.
- `eval-pass-rate` pools every run in the record. This repository shows 38%, though its latest full run passed 4 of 5.

## Proposed outcome

- The README has a quickstart whose commands work, in order, in a new repository.
- In a repository with no GitHub remote, a measure that needs GitHub says that this is why it has no value.
- The eval pass rate shown says how the agent does now, not only over everything ever recorded.

## Affected users and systems

Someone adopting asdlc in their own repository, and whoever reads `asdlc measure list` here.

## Constraints

- A run that did not pass still counts as not passed.
- A measure with no value never prints a made-up number.

## Open questions

### Q1: Which runs should the eval pass rate be over?
