---
kind: spec
---
# Spec: A requirement nobody has accepted is listed as approved

## Requirements

### R1: `asdlc requirement list` does not give a requirement that is not on `main` as `approved`

A requirement is on `main` when the intent's `spec.md` at the ref that stands for `main` holds a requirement with the same number. This and R3 apply in a repository that has a `main`. One in a spec that is uncommitted, or committed on a branch that is not merged, is not on `main`. This holds with and without `--all`, and with `--json` neither `state` nor `progress` is `approved`.

### R2: A requirement that is on `main`, and reads as `approved` today, is still listed as `approved`

### R3: A requirement that is not on `main` is left out of `asdlc requirement list` without `--all`, and listed with the state `not accepted` with it

This holds whether it would otherwise read as approved, planned, in tasks or built. With `--json`, its `progress` is `not accepted` too.

### R4: `asdlc requirement show` gives a requirement the state that `asdlc requirement list --all` gives it

## Design

`requirement list` goes on reading the documents in the checkout. Where there is no repository with a `main`, no requirement is marked and the list is as it is today. `_requirements` in `src/asdlc/cli.py` also reads the documents at the ref `git.base` gives, with `git.document_texts_at` in `src/asdlc/io/git.py`, under the same prefix for a `--root` below the top, as `_remote_library` does. A function in `src/asdlc/domain/requirements.py` takes those documents and says which requirement ids are on `main`, and `requirements` marks each one that is not. `io` and `domain` still import nothing from each other.

A marked requirement is left out of the default list and reads as `not accepted` (R3). The change to the states it can print is in `src/asdlc/domain/requirements.py` and, for what `--all` and `--json` print, `src/asdlc/presentation/text.py` and `src/asdlc/presentation/data.py`. `README.md` says what `requirement list` prints, and changes with it. The tests are in `tests/domain` for the decision and `tests/test_cli.py` for the command on a real repository.

`requirement show` is built by the same `_requirements`, so it gives the same state (R4).

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: Should a requirement that is not on `main` be left out of the list, or listed and shown as not accepted?
- answer: carried

The intent only says it is not listed as approved, and both ways meet that. Carried to C1.

### Q2: Does the same hold for a committed spec on a branch that is not merged, and for what `asdlc requirement show` and the other listings read from documents that are not on `main`?
- answer: carried

The first half follows from the intent's outcome: such a requirement is not on `main`, and R1 covers it. `requirement show` and the other listings are carried to C2.

### Q3: What must not break?
- answer: carried

Carried to C3.

### Q4: How will the owner judge that it worked?
- answer: carried

Carried to C4.

## Areas of concern

### C1: Nobody has said whether an unaccepted requirement is left out of the list or shown as not accepted
- owner: asdlc-loop

This is Q1. It has to be decided before the plan. A proposal: leave it out of the default list, which is of the requirements in force, and list it under `--all` with the state `not accepted`. The `generating-a-spec` skill runs the default list to see every requirement in force, and would then see only accepted ones. The same choice covers a requirement that would read as `planned` or `in tasks` and is not on `main`, which the intent's outcome does not name.

Decided 2026-12-25 by an agent in the owner's place: leave it out of the default list, and list it under `--all` as `not accepted` (R3). Not taken: showing it in the default list as not accepted.

### C2: `requirement show` and the intent listings still give unaccepted documents as accepted
- owner: asdlc-loop

This is the rest of Q2. With the untouched template uncommitted, `requirement show <slug>.R1` prints the state `approved`, and `intent list` gives the intent the stage `spec`. `task list` and `task show` already read the remote's `main`. A proposal: `requirement show` answers as `requirement list --all` does, because the two share their reading, and `intent list` and `intent show` are left to an intent of their own.

Decided 2026-12-25 by an agent in the owner's place: `requirement show` answers as `requirement list --all` does (R4). `intent list` and `intent show` are left to an intent of their own. Not taken: changing the intent listings here.

### C3: Nobody has said what must not break
- owner: asdlc-loop

This is Q3. A proposal: `missing-root-is-an-error.R2`, `R4` and `R6` and `other-code-fences-hide-examples.R2` and `R4`, which are all about `requirement list`, go on holding, and so does R2 here. One case needs a yes: `requirement list` also works where there is no repository with a `main`, and there nothing is on `main`, so R1 as written means nothing there is listed as `approved`.

Decided 2026-12-25 by an agent in the owner's place: the requirements named above and R2 go on holding. Where there is no repository with a `main`, the list is as it is today, so R1 and R3 are limited to a repository that has one: with no `main` there is nothing a requirement could be accepted on. Not taken: listing nothing there as `approved`.

### C4: Nobody has said how the owner will judge that it worked
- owner: asdlc-loop

This is Q4. A proposal: after `asdlc spec new <slug>` for an intent on `main`, `asdlc requirement list` does not give `<slug>.R1` as `approved`, and does once the spec is merged and fetched.

Decided 2026-12-25 by an agent in the owner's place: the check proposed above is how it is judged. Not taken: asking for more, such as an eval case, which the intent does not call for.

### C5: An unaccepted spec also takes an accepted requirement out of the list
- owner: asdlc-loop

A spec that is not on `main` and says `- replaces: <intent>.R<n>`, or names it under `retires`, makes that accepted requirement read as replaced or retired, so the default list drops it. With the line added to the untouched template and naming `missing-root-is-an-error.R2`, that requirement was no longer listed. The intent asks only about what is listed as approved, so no requirement here covers this. A proposal: only what is on `main` replaces or retires, built with this work if the owner widens the intent, and otherwise captured as its own.

Decided 2026-12-25 by an agent in the owner's place: leave it out of this work and capture it as an intent of its own. Until then, a spec that is not on `main` can still take an accepted requirement out of the default list, and with R3 its replacement is not listed there either. Not taken: widening this intent so that only what is on `main` replaces or retires.

### C6: What counts as `main` may be behind, or hold other words
- owner: asdlc-loop

The ref is `origin/main` as last fetched, or the local `main` where there is no `origin/main`. `requirement list` does not fetch, so a spec merged since the last fetch reads as not accepted. A requirement is matched by its id, so one reworded on a branch still counts as on `main` and is listed with the branch's words. A proposal: leave both, and add no fetch.

Decided 2026-12-25 by an agent in the owner's place: leave both as they are and add no fetch. Not taken: fetching in `requirement list`, or matching a requirement by its words as well as its id.
