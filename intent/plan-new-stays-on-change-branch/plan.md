---
kind: plan
---
# Plan: asdlc plan new keeps a small change on its change branch

## Files that change

- src/asdlc/domain/guard.py
- src/asdlc/cli.py
- README.md
- tests/domain/test_guard.py
- tests/test_cli.py

## Order of work

### Step 1: Write the intent's plan on the change branch when run there
- delivers: R1, R2, R3, R4, R5, R6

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

Not changed: `intent new`, `spec new`, `task new`, `branch new` and the guard's rules. `rule` in `guard.py` already lets `change/<slug>` change `intent/<slug>/plan.md`.

## Risks

- **A refusal that is skipped.** This is the part of the one step most likely to go wrong: without the call to `waiting` in `plan_new`, a plan is written on a change branch before the spec is accepted or after the intent is closed. The two refusal tests cover it.
- **A change branch behind main.** The refusal reads main, and the title is read from the working tree. On a change branch that does not hold the intent's `intent.md`, the plan may be written without the intent's title. The spec asks nothing of this, and this plan does not change how the title is read.
- **C1.** R1 replaces the whole of `new-commands-honour-nested-root.R4`, so what that requirement said of the other new commands ends too. This work changes none of them.
- **C2.** `plugins/asdlc/skills/generating-a-plan/SKILL.md` still says that `asdlc plan new` makes `plan/<slug>`, and its last step commits the plan alone and opens a pull request. Followed on a change branch, that opens a pull request holding only the plan. The spec leaves the skill as it is.

## Proof

- R1: the command test in `tests/test_cli.py` with a `plan/claims` branch there ends on `change/claims` with `intent/claims/plan.md` written.
- R2: in the command tests in `tests/test_cli.py` that succeed on `change/claims`, `git for-each-ref` is the same before and after.
- R3: the unit tests of `plan_branch` in `tests/domain/test_guard.py` for `main`, another intent's change branch and no branch, and `test_a_new_that_succeeds_ends_on_its_branch` for `plan new` in `tests/test_cli.py`.
- R4: the unit test of `plan_branch` with a task while on `change/claims`, in `tests/domain/test_guard.py`, and the `plan-new-of-a-task` case in `tests/test_cli.py`.
- R5: the command test in `tests/test_cli.py` with no spec on main exits 1 and leaves branches and files as they were.
- R6: the command test in `tests/test_cli.py` with the intent closed exits 1 and leaves branches and files as they were.

`just check` passes.
