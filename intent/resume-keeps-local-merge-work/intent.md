---
kind: intent
author: asdlc-loop
---
# Intent: task start --resume discards an unpushed local merge commit that carries work

## Problem

`asdlc task start --resume` can replace a local task branch that holds work which was never pushed, when that work is inside a merge commit.

An audit reproduced it. The local branch held the start commit and a merge of `origin/main`, made with `--no-ff --no-commit` with a file `work.py` added, and never pushed. The command exited 0 with only its usual branch and link line. `work.py` was gone, HEAD had moved and the status was clean. The commit can still be recovered from the reflog.

R8 of the building-a-task spec is about which local branch a resume may replace, and this goes past a branch that holds at most a start commit.

## Proposed outcome

- After `asdlc task start --resume`, work committed in an unpushed merge commit is still on the local branch.

## Affected users and systems

People and agents who resume a task in a checkout that already has a local branch for it.

## Constraints

- A local branch left by a start that was cut short can still be resumed.

## Open questions
