---
kind: spec
---
# Spec: No test pushes a marked change through the push hook

## Requirements

### R1: `just check` fails when the hook before `git push` refuses a push whose only rulings are marks

The push is of a branch that changes accepted work in a way the guard allows and counts, and nothing the guard denies.

### R2: The test for R1 passes with the push hook's code as it is

### R3: This work changes no file under `src/`

## Design

One test in `tests/test_cli.py`, beside `test_the_guard_hook_refuses_a_push_the_guard_denies`. It is there because what it checks is how `_guard_hook` in `src/asdlc/cli.py` uses the guard's rulings, which needs `domain` and `io` together. The rulings themselves are already unit tested in `tests/domain/test_guard.py`.

The test takes the `repository` fixture in `tests/conftest.py`, whose `main` holds `intent/claims/intent.md`. On the branch `archive/claims` it removes that file and commits, then gives `asdlc hook run guard` a `git push` of the branch through the `guard_hook` helper, and expects no output. The guard's verdict for that removal is `MARK`, and it is the branch's only change.

One marked case is enough. `_guard_hook` picks what to refuse by the verdict alone, so the task branch's marks take the same path through it as the archive branch's.

A test of this shape was tried on main at 64be351 and not kept. It passed on the code as it is, and failed with `ruling.verdict is Verdict.DENY` changed to `ruling.verdict is not Verdict.ALLOW` in `_guard_hook`. With that change and without the test, `uv run pytest -q -n 8` gave 2042 passed, so what the intent describes still holds.

The git `pre-push` hook that `asdlc hook new` writes runs `asdlc branch check` instead of `_guard_hook`. The intent is about `_guard_hook`, so that script is left as it is.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The push hook goes on refusing a push that the guard denies. | R3, and `test_the_guard_hook_refuses_a_push_the_guard_denies`, which stays as it is |
| A marked change stays allowed at push. | R1 and R2 |

## Open questions from intent

The intent carries none.

## Areas of concern
