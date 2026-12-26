---
kind: spec
---
# Spec: asdlc plan new keeps a small change on its change branch

## Requirements

In these, "the plan command" is `asdlc plan new <slug>`, with an intent's slug alone, and "the change branch" is that intent's `change/<slug>`. The command "refuses" when it says why on stderr, exits with a status other than 0 and writes no document.

### R1: Run on the change branch, the plan command writes `intent/<slug>/plan.md` and leaves the checkout on that branch
- replaces: new-commands-honour-nested-root.R4

This holds when a local `plan/<slug>` branch exists too.

### R2: Run on the change branch, the plan command makes no branch

### R3: Run anywhere else, the plan command writes the plan on `plan/<slug>`

Anywhere else includes the change branch of another intent. The branch is made, or switched to when it is there, as it is today.

### R4: `asdlc plan new <slug>/<task>` writes the task's plan on `task/<slug>/<task>`, from the change branch too

### R5: On the change branch, the plan command refuses while the intent's `spec.md` is not on `main`

### R6: On the change branch, the plan command refuses when the intent is closed

## Design

Today `plan_new` in `src/asdlc/cli.py` sets the branch to `plan/<slug>`, or to `task/<slug>/<task>`, and `_on_branch` switches to it or makes it. `_on_branch` returns at once when the checkout is on the branch already, and otherwise asks `waiting`, in `src/asdlc/domain/guard.py`, only for a branch it is about to make.

- **The decision.** `src/asdlc/domain/guard.py` gains a function that takes the slug, the task or none, and the current branch, and gives the branch the plan is written on: the current one when there is no task and it is `change/<slug>`, and otherwise the one the command names today (R1 to R4).
- **The refusal.** When the answer is the change branch, `plan_new` asks `waiting` for it before writing, and refuses with what it says. `_on_branch` would not ask, because the checkout is on the branch already. `waiting` covers both a spec that is not on `main` and a closed intent (R5, R6).
- **The command.** `plan_new` reads the current branch with `git.current_branch`, which is there in `src/asdlc/io/git.py`. It still fetches first, and still takes the title from the intent. A `plan.md` that exists is refused as it is today.
- **What says so.** The docstring of `plan_new`, which is its help, and the row for `asdlc plan new` in `README.md` say that on the change branch the plan is written there.
- **Not changed.** `intent new`, `spec new`, `task new` and `branch new`, and the guard's rules. The guard already lets `change/<slug>` change `intent/<slug>/plan.md`.

**The requirement this ends.** `new-commands-honour-nested-root.R4` says that at the repository's top the new commands write the same document on the same branch as they did when it was written. R1 makes that untrue of `plan new` on a change branch. See C1.

Tests: the decision is a unit test on plain data in `tests/domain/test_guard.py`. `tests/test_cli.py` runs the command on a real repository on a change branch, for the branch the checkout ends on, the file and the branches that exist, and once for a refusal.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Anywhere else, a plan still starts its own branch. | R3 and R4. |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: Ending `new-commands-honour-nested-root.R4` ends more than this intent contradicts
- owner: Bruk Habtu

That requirement covers all four new commands, and this intent changes one case of one of them. A requirement is ended whole, so what it says of `intent new`, `spec new` and `task new` ends too, though nothing here changes them.

**Decided 2026-12-25 by an agent in the owner's place:** end it, as R1 does.

Reason: it was the promise that the nested `--root` change altered nothing at the top, and this work changes none of the other three commands.

Not taken: dropping the `replaces` line, which would leave two requirements in force that disagree about a change branch.

### C2: The `generating-a-plan` skill still speaks of `plan/<slug>`
- owner: Bruk Habtu

`plugins/asdlc/skills/generating-a-plan/SKILL.md` says that `asdlc plan new` makes the branch `plan/<slug>`, and its last step commits the plan alone and opens a pull request titled `Plan: <title>`. Run on a change branch, the command will not make that branch, and following the last step would open a pull request from `change/<slug>` that holds only the plan, before any code. The intent asks for where the plan is written and says nothing of the skill.

**Decided 2026-12-25 by an agent in the owner's place:** leave the skill as it is here, and capture what it does for a small change as an intent of its own.

Reason: the intent asks only where the plan is written.

Not taken: changing the skill and its eval cases as part of this work.
