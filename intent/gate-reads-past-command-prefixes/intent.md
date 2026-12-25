---
kind: intent
author: asdlc-loop
---
# Intent: The merge gate misses a push or merge behind a prefix with an option, a path to env, nice or elif

## Problem

The merge gate does not find the program when an ordinary prefix comes before it. `acts` in `src/asdlc/domain/merge.py` returns nothing for each of these:

- `env -u GH_TOKEN git push origin main`
- `command -p git push origin main`
- `time -p git push origin main`
- `/usr/bin/env git push origin main`
- `/usr/bin/env gh pr merge 1`
- `nice git push origin main`
- `if false; then :; elif git push origin main; then :; fi`

This was run on `main` at b49325c, with `task/x` as the checked-out branch. None of these is a limit the README states. An audit judged `env -u GH_TOKEN` and `/usr/bin/env` the most plausible in real use.

The open intent `push-behind-shell-syntax-seen` is about the guard, not the merge gate, and also names `env` and `time`.

## Proposed outcome

- Without a grant, each of the seven commands above is refused.

## Affected users and systems

Anyone with the plugin who relies on it to stop their agent merging or pushing to `main` without a grant.

## Constraints

- A command that merges nothing, moves no `main` and records no grant is not refused.
- With a grant, the session's main agent can still merge and push to `main`.

## Open questions

### Q1: How does this fit with `push-behind-shell-syntax-seen`, since both concern a command that sits behind a prefix?
