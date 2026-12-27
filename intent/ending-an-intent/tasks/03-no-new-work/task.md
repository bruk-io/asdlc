---
kind: task
step: 3
delivers: [R14, R15, R16, R17, R18, R19]
size: 3
---
# Task: No new work and no archiving under a closed intent

## What to build

Plan step 3. The one fact is that `intent/<slug>/closed.md` is on `main`.

In `src/asdlc/domain/guard.py`, add one pure function that takes a slug and the files on main and says why the intent is closed, or nothing.

- `waiting` asks it for `intent/`, `spec/`, `plan/`, `tasks/`, `task/<slug>/<task>`, `change/` and `close/` branches. That covers `branch new`, and `spec new`, `plan new` and `task new` when `_on_branch` would make a branch.
- `rule` asks it first for the `intent/`, `spec/`, `plan/`, `tasks/`, `task/` and `change/` branches, and denies every path, code included. `task stop` already asks `rule` through `_guarded` before it pushes, so it needs no check of its own.
- `rule` on an `archive/` branch denies any path under `intent/<slug>/` when that intent is closed. Paths outside `intent/`, and intents that are not closed, are judged as today.

In `src/asdlc/cli.py`, `intent_new` asks the same function for its slug and for `--parent`, and exits 1 before `_on_branch`. `_on_branch` does not call `waiting` for a branch that already exists, so the check in `waiting` is not enough for `intent new`.

This task does not add the `close/<slug>` branch itself: `prerequisite` and `rule` get it in the task for step 4. `waiting` returns early for a branch with no prerequisite, so ask the new function before that return.

## Done when

- `just check` passes, and its output is in the pull request.
- With `closed.md` on `main`, `waiting` refuses each of the seven kinds of branch of that slug and still allows `archive/<slug>`.
- `branch new`, `spec new`, `plan new` and `task new` exit 1, say the intent is closed and make no branch.
- `intent new <slug>`, with and without a local `intent/<slug>` branch, and `intent new <child> --parent <slug>` exit 1 and write nothing.
- The guard denies every path on the `intent/`, `spec/`, `plan/`, `tasks/`, `task/` and `change/` branches of the slug, and `task stop` pushes nothing.
- An `archive/` branch is denied every path under a closed intent, and is judged as before for other paths.
- A `closed.md` that is not on `main` refuses nothing.
- Other slugs behave as before.
