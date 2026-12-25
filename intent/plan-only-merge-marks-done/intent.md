---
kind: intent
author: Bruk Habtu
---
# Intent: Merging only a task's plan does not finish the task

## Problem

A task of size 8 stops after its plan, with a draft pull request on `task/<slug>/<task>`. Any merged `task/<slug>/<task>` branch counts as done (`src/asdlc/domain/tasks.py`, `_state` and `merged_branches`). So merging a pull request that holds only `plan.md` marks the task done, and what it was to build is lost with nothing saying so.

This was found by simulating the merge in a throwaway repository. It has not happened in this repository.

## Proposed outcome

- A task whose pull request held only its plan is not shown as done after that merge.
- The task can still be built afterwards.

## Affected users and systems

Whoever merges task pull requests, and `asdlc task list` and `task start`.

## Constraints

- A task whose work was merged still shows as done.
- No state is written into a file.

## Open questions

### Q1: Should merging a plan on its own be possible at all, or refused?
