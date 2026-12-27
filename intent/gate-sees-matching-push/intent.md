---
kind: intent
author: asdlc-loop
---
# Intent: The merge gate does not see a matching push that moves main

## Problem

The accepted requirement `unaccepted-work-on-main.R2` says that without a grant, an agent's `git push` that would move `main` is refused. A matching push pushes every branch whose name exists on both sides, `main` among them, and a configured refspec such as `refs/heads/*:refs/heads/*` pushes every local branch. The merge gate sees neither. With `task/x` checked out, `acts` in `src/asdlc/domain/merge.py` returns nothing for each of these:

- `git push origin :`
- `git push origin +:`
- `git -c push.default=matching push`
- `git -c remote.origin.push=refs/heads/*:refs/heads/* push`

This was run on `main` at b49325c. No real push was run, so only what the gate answers was reproduced. An audit judged these spellings unlikely to be typed by accident.

## Proposed outcome

- Without a grant, each of the four commands above is refused.

## Affected users and systems

Anyone with the plugin who relies on it to stop their agent merging or pushing to `main` without a grant.

## Constraints

- A command that merges nothing, moves no `main` and records no grant is not refused.
- With a grant, the session's main agent can still merge and push to `main`.

## Open questions

### Q1: Is a matching push set in the repository's or the person's git configuration, and run as a plain `git push`, seen by the gate?

This was not tried.
