---
kind: plan
---
# Plan: An accepted intent can be ended

## Files that change

- src/asdlc/templates/closed.md (new)
- src/asdlc/domain/documents.py
- src/asdlc/domain/scaffold.py
- src/asdlc/domain/lint.py
- src/asdlc/domain/requirements.py
- src/asdlc/domain/tasks.py
- src/asdlc/domain/build.py
- src/asdlc/domain/guard.py
- src/asdlc/domain/measures.py
- src/asdlc/presentation/text.py
- src/asdlc/cli.py
- .claude/workflows/asdlc-loop.js
- .claude/workflows/asdlc-workflow-generator.js
- tests/domain/test_documents.py
- tests/domain/test_scaffold.py
- tests/domain/test_lint.py
- tests/domain/test_requirements.py (new)
- tests/domain/test_tasks.py
- tests/domain/test_build.py
- tests/domain/test_guard.py
- tests/domain/test_measures.py
- tests/presentation/test_text.py
- tests/test_cli.py
- tests/test_task_start.py
- tests/test_task_stop.py
- README.md
- CLAUDE.md

## Order of work

The command and the `close/<slug>` branch come last. Until then the guard lets no branch add a `closed.md`, so nothing can be closed before asdlc honours it.

### Step 1: The closing is a document
- delivers: R5, R6

In `src/asdlc/domain/documents.py`, add `Kind.CLOSED`, `closed.md` to `_FILES`, `author` as its one required key with nothing optional, no marks, `Closed` to the prefixes `_TITLE` strips, and `closed.md` to the "not a document" message. Add `src/asdlc/templates/closed.md`: frontmatter `kind: closed` and `author`, the heading `# Closed: <the intent's title>`, and `## Why` with a placeholder that opens and closes on one line, so `filled` drops it. Add `Closed` to `_KINDS` in `src/asdlc/domain/scaffold.py`. In `lint` in `src/asdlc/domain/lint.py`, add a finding for a `closed.md` with no filled line under `## Why`, and one for a `closed.md` with no `intent.md` beside it. In `CLAUDE.md`, the line for `src/asdlc/templates/` no longer says there are four documents.

### Step 2: A closed intent reads as closed
- delivers: R9, R10, R11, R12, R13

An intent is closed, to these readers, when the documents they are given hold a `Kind.CLOSED` one with its slug.

- `src/asdlc/domain/tasks.py`: add `Stage.CLOSED`, which `_stage` answers before any other, and `State.CLOSED`, which `tasks` gives each task that is not merged, ahead of in review, claimed, waiting and ready.
- `src/asdlc/domain/requirements.py`: every requirement of a closed intent has standing `retired`, unless something replaces it. `replaces`, `replaced_by`, `retired_by` and what the closed spec itself replaces and retires stay as they are.
- `src/asdlc/domain/build.py`: `refusal` answers that the intent is closed for a task in `State.CLOSED`, after the checks of the checkout, the worktrees and whether the task is on main, and before it looks at `resume`.
- `.claude/workflows/asdlc-loop.js`: add `closed` to the stages and the task states `STATE` accepts, never put a closed intent in `uncut`, and `skip` a resume asked for a closed task.

### Step 3: No new work and no archiving under a closed intent
- delivers: R14, R15, R16, R17, R18, R19

In `src/asdlc/domain/guard.py`, add one pure function that takes a slug and the files on main and says why the intent is closed, or nothing: it is closed when `intent/<slug>/closed.md` is among them.

- `waiting` asks it for `intent/`, `spec/`, `plan/`, `tasks/`, `task/<slug>/<task>`, `change/` and `close/` branches. That covers `branch new`, and `spec new`, `plan new` and `task new` when `_on_branch` would make a branch.
- `rule` asks it first for the `intent/`, `spec/`, `plan/`, `tasks/`, `task/` and `change/` branches, and denies every path, code included. `task stop` already asks `rule` through `_guarded` before it pushes, so it needs no check of its own.
- `rule` on an `archive/` branch denies any path under `intent/<slug>/` when that intent is closed. Paths outside `intent/`, and intents that are not closed, are judged as today.

In `src/asdlc/cli.py`, `intent_new` asks the same function for its slug and for `--parent`, and exits 1 before `_on_branch`. `_on_branch` does not call `waiting` for a branch that already exists, so the check in `waiting` is not enough for `intent new`.

### Step 4: `asdlc intent close`
- delivers: R1, R2, R3, R4, R7, R8, R20

Needs steps 2 and 3.

- `src/asdlc/domain/guard.py`: add `close/<slug>` to `prerequisite`, needing `intent/<slug>/intent.md`. Add a case to `rule` that allows `intent/<slug>/closed.md` when the intent is on main and the closing is not, and denies every other path. Name `close/<slug>` in the module's docstring and in the message that lists the branches.
- `src/asdlc/domain/tasks.py`: a pure function that picks, from the open pull requests (`Pull`), those on an `intent/`, `spec/`, `plan/`, `tasks/`, `task/` or `change/` branch of a slug.
- `src/asdlc/presentation/text.py`: the line for each such pull request, and the line that says they could not be listed.
- `src/asdlc/cli.py`: `asdlc intent close <slug>`, with `--author` defaulting to `git.user_name` and the `universal` flags. It asks `waiting` for `close/<slug>` before it makes or switches to a branch, since `_on_branch` does not for a branch that exists. It then gets onto the branch with `_on_branch`, writes `closed.md` with the title from `_title_of` through `_start`, and prints the path. On stderr it reports the pull requests from `_pulls`. It makes no commit, push or pull request.
- `src/asdlc/domain/measures.py`: add `close` to `_GATES`.
- `README.md`: the command, the branch, the `closed` stage and state, what closing does to requirements and tasks, and that an archive branch cannot move or delete a closed intent's documents.
- `CLAUDE.md`: "The loop" says a closing is added on `close/<slug>` and accepted by a person's merge.

## Risks

- Step 3 is the riskiest. A way of going on with work that asks neither `waiting` nor `rule`, and is never pushed, stays open.
- A command that reads `main` knows of a closing only once that `main` has been fetched.
- `intent list`, `intent show` and `requirement list` read the checkout, so a checkout of `close/<slug>` shows the closing before its merge.
- A task not yet on main when its intent is closed is refused by `task start` as not on main yet, not as closed. Its `tasks/<slug>` branch cannot be pushed.
- An installed copy of asdlc from before this work does not know `closed.md`: its lint reports it as not a document, its guard denies it on `close/<slug>`, and it honours no closing. `plugins/asdlc/.claude-plugin/plugin.json` names a version and a copy is installed once for each, so an install can stay old. This plan does not change the version.
- The `asdlc-loop` workflow tells a builder to remove its clone when `task stop` will not push. A task whose intent is closed while it is being built loses that work (C3).
- C2: closing removes no code, and the closing pull request shows one new file.
- C3: unpushed work on a closed intent's branch cannot be pushed from it, and a check that passed before the closing stays green until it runs again.
- C4: child intents stay open.
- C5: a requirement replaced by one that was never built stays out of force.
- C8: a session could write the reason, and lint checks only that there is one.
- C9: nothing here refuses a merge of a `close/` pull request by an agent a person has granted.
- C10: asdlc does not print who merged a closing.
- C11: once `closed.md` is on main, no branch the guard allows can undo a closing made by mistake.

## Proof

- R1: `tests/test_cli.py`, `intent close` leaves the checkout on `close/<slug>` made from main, writes `closed.md` with git's `user.name` or `--author`, and prints its path alone.
- R2: `tests/test_cli.py`, a slug with no `intent.md` on main exits 1, says why, and leaves no file and no branch. The reason is tested in `tests/domain/test_guard.py`.
- R3: the same two files, for a `closed.md` already on main, with and without a `close/<slug>` branch left over.
- R4: `tests/domain/test_tasks.py` for which pull requests are picked, `tests/presentation/test_text.py` for the wording, and `tests/test_cli.py` for the stderr lines, with them listed and not listed.
- R5: `tests/domain/test_lint.py`, a missing `## Why`, an empty one and the placeholder are findings and a reason is not. `tests/domain/test_documents.py`, `tests/domain/test_scaffold.py` and `tests/test_templates.py` cover the new kind.
- R6: `tests/domain/test_lint.py`, a `closed.md` with no `intent.md`.
- R7: `tests/domain/test_guard.py`, `close/<slug>` allows `closed.md` and denies every other path, and denies `closed.md` when the intent is not on main.
- R8: `tests/domain/test_guard.py`, a `closed.md` on main is denied on `close/<slug>`.
- R9: `tests/domain/test_tasks.py` for the stage, and `tests/test_cli.py` for `intent list` and `intent show`.
- R10: `tests/domain/test_tasks.py`, waiting, ready, claimed and in review tasks read as closed and a done one as done.
- R11: `tests/domain/test_build.py` for the reason, for a start and a resume, and `tests/test_task_start.py` that nothing changes.
- R12: `tests/domain/test_requirements.py`, built and unbuilt requirements read as retired and a replaced one as replaced, and `lineage` of a closed requirement that replaced another holds both.
- R13: `tests/domain/test_requirements.py`, what the closed spec replaced or retired reads as before the closing.
- R14: `tests/domain/test_guard.py` for `waiting` on each branch, and `tests/test_cli.py` that `branch new` makes none and still makes `archive/<slug>`.
- R15: `tests/test_cli.py`, `spec new`, `plan new` and `task new` exit 1 and make no branch.
- R16: `tests/domain/test_guard.py` for every path on each branch, and `tests/test_task_stop.py` that nothing is pushed.
- R17: `tests/test_cli.py`, `intent new <child> --parent <slug>` exits 1 and writes nothing.
- R18: `tests/test_cli.py`, `intent new <slug>` exits 1, with and without a local `intent/<slug>` branch.
- R19: `tests/domain/test_guard.py`, an `archive/` branch is denied every path under a closed intent and judged as before for others.
- R20: `tests/domain/test_measures.py`, a merged `close/` pull request is counted in `gate-waiting`.
- The whole, and C6: `just check`, and `uv run asdlc document check` on the documents on main, which prints nothing new.
- C7: after step 4, the owner closes one real intent he names, and `asdlc intent show` reads it as `closed`.
