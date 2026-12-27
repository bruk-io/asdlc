---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5, R6]
size: 2
---
# Task: Write the intent's plan on the change branch when run there

## What to build

A small intent is built on `change/<slug>` with its plan as the first commit, but `asdlc plan new <slug>` run there switches to `plan/<slug>`. Make it write `intent/<slug>/plan.md` on the change branch instead. This is all of step 1 of `intent/plan-new-stays-on-change-branch/plan.md`; the requirements are in `spec.md` beside it.

- **The decision.** In `src/asdlc/domain/guard.py`, add a pure function `plan_branch(slug: str, task: str | None, current: str) -> str` that gives the branch a plan is written on. With a task it is `task/<slug>/<task>`, whatever `current` is. With none, it is `change/<slug>` when `current` is exactly that, and `plan/<slug>` otherwise.
- **The command.** In `plan_new` in `src/asdlc/cli.py`, replace the line that sets `branch` with a call to `plan_branch`, passing `git.current_branch(root)`. That needs `root`, so the call comes after `_repository`. Keep `_fetched` before anything reads main.
- **The refusal.** `_on_branch` returns at once when the checkout is on the branch already, so it never asks `waiting` on the change branch. When the branch is `change/<slug>`, have `plan_new` ask `waiting(branch, git.documents_on(root, ref))` before `_write`, and when it gives a reason, raise `_fail` with that reason and status `FAILED`. `waiting` is imported in `cli.py` already. A `plan.md` that exists is still refused by `_write`.
- **What says so.** Add to the docstring of `plan_new`, which is its help, and to the `asdlc plan new` row in the command table of `README.md`, that run on `change/<slug>` the intent's plan is written there.
- **Unit tests,** in `tests/domain/test_guard.py`, for `plan_branch`: on `change/claims`; on `main`, on another intent's change branch and on no branch (`""`); and with a task while on `change/claims`.
- **Command tests,** in `tests/test_cli.py`, on the `repository` fixture, whose main holds the `claims` intent and no spec for it:
  - With `intent/claims/spec.md` committed to main, a local `plan/claims` branch made, and the checkout on a new `change/claims`: `plan new claims` exits 0 and prints `intent/claims/plan.md`, the file is there, the checkout is still on `change/claims`, and `git for-each-ref` prints what it printed before.
  - The same with no `plan/claims` branch, with the same checks, so that no branch is made.
  - On `change/claims` with no spec on main: exit 1, stderr names `intent/claims/spec.md`, and `refs_and_changes` is what it was.
  - With the spec and then `close_claims` on main, and the checkout on `change/claims`: exit 1, stderr says the intent is closed, and `refs_and_changes` is what it was.

Not changed: `intent new`, `spec new`, `task new`, `branch new` and the guard's rules. `rule` in `guard.py` already lets `change/<slug>` change `intent/<slug>/plan.md`. The `generating-a-plan` skill stays as it is (C2 in the spec).

## Done when

- `asdlc plan new <slug>` run on `change/<slug>` writes `intent/<slug>/plan.md` and leaves the checkout on that branch, with a local `plan/<slug>` branch and without one (R1).
- That run makes no branch (R2).
- Run anywhere else, the change branch of another intent included, it writes the plan on `plan/<slug>` (R3).
- `asdlc plan new <slug>/<task>` writes on `task/<slug>/<task>`, from the change branch too (R4).
- On the change branch with no `spec.md` on `main`, and on the change branch of a closed intent, it says why on stderr, exits 1 and writes no document (R5, R6).
- The help of `plan new` and its row in `README.md` say that on the change branch the plan is written there.
- The unit tests of `plan_branch` and the four command tests above are there, and `just check` passes.
