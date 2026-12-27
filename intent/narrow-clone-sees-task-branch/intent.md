---
kind: intent
author: asdlc-loop
---
# Intent: In a single-branch or shallow clone, a just-started task reads as not on the remote

## Problem

In a single-branch clone or a shallow clone, a task that was just started cannot be stopped or resumed: asdlc says its branch is not on the remote. `git clone --depth` makes a single-branch clone unless told otherwise; a shallow clone that fetches every branch is not affected.

An audit reproduced this with `--single-branch`, and separately with `--depth 1` over `file://`. `asdlc task start` exited 0 and opened the draft pull request, but no `refs/remotes/origin/task/...` ref appeared. `asdlc task stop` then exited 1 with "it is not started: its branch ... is not on the remote. Start it: asdlc task start", and `--resume` gave the same refusal. `asdlc task list` still showed the task as claimed, so the task was stuck in that clone. The audit found no mention of this limit in `intent/`, `src/` or `plugins/`.

## Proposed outcome

- In a single-branch clone, a task started there can be stopped and resumed there.
- The same is true in a `--depth 1` clone.

## Affected users and systems

Anyone who builds tasks in a single-branch or shallow clone: `asdlc task start`, `asdlc task stop` and resuming a task.

## Constraints

- In a clone that fetches every branch today, asdlc still learns of every branch it learns of today.
- A task whose branch really is not on the remote is still refused.

## Open questions

### Q1: May asdlc bring into a narrow clone more branches than that clone was set up to fetch?
