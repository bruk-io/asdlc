---
kind: intent
author: asdlc-loop
---
# Intent: No test pushes a marked change through the push hook

## Problem

The guard allows some changes to accepted work and counts them: its verdict for them is `MARK`. An archive branch removing a document that is on main is one, and a task branch editing its `task.md` or its intent's `plan.md` is another. The hook before `git push` (`_guard_hook` in `src/asdlc/cli.py`) refuses only a push with a `DENY` ruling.

No test pushes a marked change through that hook. On main at 18206b0, changing `ruling.verdict is Verdict.DENY` to `ruling.verdict is not Verdict.ALLOW` in `_guard_hook` and running `uv run pytest -q -n 8` gave 860 passed. With that change, the hook would refuse the marked changes above at push.

## Proposed outcome

- A test fails when the push hook refuses a push whose only rulings on accepted work are marked ones.
- That test passes on the code as it is.

## Affected users and systems

People who change `asdlc`, and anyone with the plugin who pushes a change to accepted work that the guard allows and counts.

## Constraints

- The push hook goes on refusing a push that the guard denies.
- A marked change stays allowed at push.

## Open questions
