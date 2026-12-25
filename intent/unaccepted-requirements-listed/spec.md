---
kind: spec
---
# Spec: A requirement nobody has accepted is listed as approved

## Requirements

### R1: `asdlc requirement list` does not give a requirement that is not on `main` as `approved`

A requirement is on `main` when the intent's `spec.md` at the ref that stands for `main` holds a requirement with the same number. One in a spec that is uncommitted, or committed on a branch that is not merged, is not on `main`. This holds with and without `--all`, and with `--json` neither `state` nor `progress` is `approved`.

### R2: A requirement that is on `main`, and reads as `approved` today, is still listed as `approved`

## Design

`requirement list` goes on reading the documents in the checkout. `_requirements` in `src/asdlc/cli.py` also reads the documents at the ref `git.base` gives, with `git.document_texts_at` in `src/asdlc/io/git.py`, under the same prefix for a `--root` below the top, as `_remote_library` does. A function in `src/asdlc/domain/requirements.py` takes those documents and says which requirement ids are on `main`, and `requirements` marks each one that is not. `io` and `domain` still import nothing from each other.

What the list does with a marked requirement is C1, and is not decided here. A change to the states it can print would be in `src/asdlc/domain/requirements.py` and, for what `--all` and `--json` print, `src/asdlc/presentation/text.py` and `src/asdlc/presentation/data.py`. `README.md` says what `requirement list` prints, and changes with it. The tests are in `tests/domain` for the decision and `tests/test_cli.py` for the command on a real repository.

`requirement show` is built by the same `_requirements`, so whether it changes too is C2.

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

### C2: `requirement show` and the intent listings still give unaccepted documents as accepted
- owner: asdlc-loop

This is the rest of Q2. With the untouched template uncommitted, `requirement show <slug>.R1` prints the state `approved`, and `intent list` gives the intent the stage `spec`. `task list` and `task show` already read the remote's `main`. A proposal: `requirement show` answers as `requirement list --all` does, because the two share their reading, and `intent list` and `intent show` are left to an intent of their own.

### C3: Nobody has said what must not break
- owner: asdlc-loop

This is Q3. A proposal: `missing-root-is-an-error.R2`, `R4` and `R6` and `other-code-fences-hide-examples.R2` and `R4`, which are all about `requirement list`, go on holding, and so does R2 here. One case needs a yes: `requirement list` also works where there is no repository with a `main`, and there nothing is on `main`, so R1 as written means nothing there is listed as `approved`.

### C4: Nobody has said how the owner will judge that it worked
- owner: asdlc-loop

This is Q4. A proposal: after `asdlc spec new <slug>` for an intent on `main`, `asdlc requirement list` does not give `<slug>.R1` as `approved`, and does once the spec is merged and fetched.

### C5: An unaccepted spec also takes an accepted requirement out of the list
- owner: asdlc-loop

A spec that is not on `main` and says `- replaces: <intent>.R<n>`, or names it under `retires`, makes that accepted requirement read as replaced or retired, so the default list drops it. With the line added to the untouched template and naming `missing-root-is-an-error.R2`, that requirement was no longer listed. The intent asks only about what is listed as approved, so no requirement here covers this. A proposal: only what is on `main` replaces or retires, built with this work if the owner widens the intent, and otherwise captured as its own.

### C6: What counts as `main` may be behind, or hold other words
- owner: asdlc-loop

The ref is `origin/main` as last fetched, or the local `main` where there is no `origin/main`. `requirement list` does not fetch, so a spec merged since the last fetch reads as not accepted. A requirement is matched by its id, so one reworded on a branch still counts as on `main` and is listed with the branch's words. A proposal: leave both, and add no fetch.
