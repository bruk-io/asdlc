---
kind: spec
---
# Spec: The new commands ignore a nested --root and write to the top-level intent folder

## Requirements

### R1: No new command exits 0 after writing a document outside a `--root` below the repository's top

The new commands are `intent new`, `spec new`, `plan new` and `task new`.

### R2: A new command that refuses a `--root` below the top exits non-zero and says why

### R3: A new command that refuses a `--root` below the top changes nothing

The checkout stays on the branch it was on, no branch or commit is made, and no file is added or changed.

### R4: At the repository's top, the new commands write the same document on the same branch as they do today

This holds with `--root` naming the top and with no `--root`.

## Design

Today `--root` reaches the new commands only as a way to find the repository. `intent_new`, `spec_new`, `plan_new` and `task_new` in `src/asdlc/cli.py` call `_repository`, which asks git for the top of the checkout. From there the branch, the file and what is read from `main` are all the top's.

The design below refuses such a `--root` (see C1).

- **The decision.** `src/asdlc/domain/roots.py` gains a function that takes the facts in `Root` and says whether a new command refuses it: `--root` was given, and it sits below its top. The existing `refusal` is not changed.
- **The facts.** `cli.py` finds the top with `git.top`, as `_refuse_root` does, so `GIT_DIR` does not make a nested folder read as a top.
- **When.** Each of the four commands asks before anything else, so before `_on_branch` switches or creates a branch and before `_record_start` makes `intent new`'s first commit. The check is not put in `_start`: that runs after both, and `intent close` uses it too (C2).
- **What it says.** `src/asdlc/presentation/text.py` gains the wording: `--root` is below the repository's top, which it names, and the new commands write only at the top. The exit status is 2, as `task start` gives for the same `--root`.
- **No `--root`.** A run with no `--root` from a folder below the top is not refused. It writes under the top's `intent/`, as it does today.
- **Not changed.** `_top`, `_remote_library` and `_refuse_root`, so `task start`, `task stop`, `task list`, `task show`, `document check` and `requirement list` behave as they do now.

Tests: the decision is a unit test on plain data in `tests/domain`. `tests/test_cli.py` runs each new command once with a `--root` below the top and checks the exit status, the message, the current branch and `git status`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The new commands work as they do today at the repository's top. | R4. Only a given `--root` below the top is refused. |
| `asdlc task list` and `task show` still read the documents under a `--root` below the top, and `task start` and `task stop` still refuse one. | The design changes only the four new commands: none of the code those four task commands use for `--root` is changed. |

## Open questions from intent

### Q1: Should the new commands write under a nested `--root`, or refuse it?
- answer: carried

Carried to C1. The intent's outcomes allow either, and nothing in the code settles which.

## Areas of concern

### C1: Whether a nested `--root` is refused or written under has not been decided
- owner: Bruk Habtu

R1 and R4 hold either way. R2 and R3 say what a refusal does.

Proposed, and what the design says: refuse. It is the smaller change, and it matches `task start` and `task stop`. `asdlc task list` still reads a nested root's documents, but no new command could add one there, so the documents of a folder such as `examples/claims` go on being written by hand.

The other choice is to write under the nested root. The new commands would then work on the worked example. It needs more than a new path: `_on_branch` and `intent new` read the top's `intent/` on `main` to decide whether a branch may start, `_title_of` and `task new` read the top's documents, and the branch names do not say which folder a slug belongs to. Choosing it changes the design and ends R2 and R3 before they are built.

Decided 2026-12-25 by an agent in the owner's place: refuse a nested `--root`. Not taken: writing under it.

### C2: `intent close` writes a document under the top with a nested `--root` too
- owner: Bruk Habtu

`intent close` finds the repository and writes its file the same way the new commands do. This was read in the code and not run. The intent names the four new commands only. Proposed: leave `intent close` as it is here, and capture it as an intent of its own, with any other command that changes the repository under a nested `--root`.

Decided 2026-12-25 by an agent in the owner's place: leave `intent close` as it is here, and capture it as an intent of its own, with any other command that changes the repository under a nested `--root`. Not taken: having this spec refuse it for `intent close` too.
