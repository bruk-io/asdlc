---
kind: task
step: 1
delivers: []
size: 3
---
# Task: Try that an eval run can be isolated

## What to build

Step 1 of the plan, whole. Run `claude -p` in a scratch folder with the flags and the built environment the step lists, under a limit of $2 in total across every trial call, and write what a run sees to `docs/eval-isolation.md` (new), with the exact command that isolates it. The record holds no local path, account detail or secret: the repository is public. When any of the step's stop conditions holds, end with `asdlc task stop --message`, say on the pull request that it is not to be merged (green checks still mark it ready), and take it to the owner.

It is a 3: little code, and one unknown that can send steps 6 to 8 back.

## Done when

- `docs/eval-isolation.md` answers each thing the step says to record, and gives the command.
- No stop condition held, and the record says what showed it for each.
- No secret, account detail or local path is in it.
- `just check` passes.
