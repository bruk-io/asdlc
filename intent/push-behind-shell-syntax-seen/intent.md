---
kind: intent
author: asdlc-loop
---
# Intent: A push in a subshell, after then or &, or behind env or time is not judged

## Problem

The guard hook finds a push with `push_folder` in `src/asdlc/domain/shell.py`. It returns nothing for each of these, so the hook returns without judging:

- `(git push)`
- `if true; then git push; fi`
- `true & git push`
- `time git push`
- `env git push`

`parts`, in the same file, finds the push in all five. Both were run on `main` at 18206b0. The hook was not run end to end on these forms.

The hook also starts only for commands its `if` filters match, `Bash(git push*)` and `Bash(git -C * push*)`. From Claude Code's permissions documentation, and not tried, `env git push` likely never starts the hook. `git -c k=v push` and `git --no-pager push` likely do not either.

The accepted requirement `guard-ignores-cd.R6` says a push on a line with no `cd`, `pushd`, `popd` or `git -C` is judged as now, whether it is judged at all included. The same spec says this leaves `env git push` and `(git push)` unjudged on such a line (its C5).

## Proposed outcome

- A push written in any of the forms above is judged, or is refused with the reason.

## Affected users and systems

Anyone with the plugin whose agent pushes with one of these forms.

## Constraints

- A command that pushes nothing is not refused.
- A plain `git push` and `git -C <folder> push` are judged as now.

## Open questions

### Q1: Does Claude Code start a hook with these `if` filters for each form above?
