---
kind: intent
author: asdlc-loop
---
# Intent: The merge gate does not read commands inside backticks

## Problem

The merge gate does not read a command written inside backticks. `acts` in `src/asdlc/domain/merge.py` returns nothing for each of these:

- ``x=`gh pr merge 1` ``
- ``echo "`git push origin main`" ``
- `` `git push origin main` ``

It does find the push in `echo $(git push origin main)`. This was run on `main` at b49325c, with `task/x` as the checked-out branch.

The README lists what gets past the gate, a script, an alias or `bash -c`, and backticks are not among them. An audit judged that an agent is unlikely to merge or push inside backticks by accident.

## Proposed outcome

- Without a grant, each of the three backtick commands above is refused.

## Affected users and systems

Anyone with the plugin who relies on it to stop their agent merging or pushing to `main` without a grant.

## Constraints

- Backticks the shell does not run, such as those inside single quotes, do not get a command refused.
- A command that merges nothing, moves no `main` and records no grant is not refused.
- With a grant, the session's main agent can still merge and push to `main`.

## Open questions
