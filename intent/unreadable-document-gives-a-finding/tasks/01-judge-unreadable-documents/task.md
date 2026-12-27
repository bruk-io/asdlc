---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Judge unreadable documents in lint

## What to build

Step 1 of `intent/unreadable-document-gives-a-finding/plan.md`. Groundwork for the other tasks: no command's output changes, since nothing passes the new argument yet. Read the intent, spec and plan beside this task first.

It is a 5 because every rule between documents in `lint` has to be gone through, and a mistake either way is quiet: a missed rule tells a readable document that something is missing, and one silenced too widely hides a real fault.

In `src/asdlc/domain/lint.py`, `lint`, `library` and `library_under_policies` take an optional `unreadable`: `(path from root, reason)` pairs of plain strings. The reasons tell apart at least a dangling symlink, a directory, a file that is not UTF-8 and one the person may not open.

- `library` makes one `Finding` with rule `unreadable` for each pair, with a message that says why. Such a path gets no other finding of its own, not even `place`. A dangling symlink whose file name starts `.#` makes none, and counts for nothing below (R12).
- The rules between documents take an unreadable document as there and judge nothing about its contents (R14). Go through each that asks whether something exists: `chain` (spec, plan, closed, task and task plan), `parent`, `child`, `replaces`, `retires`, `delivers` (on plans and tasks, also into another intent), `step`, `depends`, and the `coverage` finding "no task was cut from", which is left out when any `task.md` of that intent is unreadable. Map a path to its intent, kind and task with `place` from `src/asdlc/domain/documents.py`.
- When a rule leaves out a finding because of an unreadable document, that document's finding records the slug of the intent the finding was about, in a new field `concerns` of `Finding` in `src/asdlc/domain/documents.py`, empty by default. `about` picks a finding whose path is the intent's or whose `concerns` names it. `data.finding` in `src/asdlc/presentation` lists its keys, so the JSON does not change.

Unit tests go in `tests/domain/test_lint.py`, on plain data.

## Done when

- Each reason gives one `unreadable` finding with its path and a message saying why, and that path gets no other finding.
- A dangling `.#` entry gives no finding and changes nothing any rule says.
- `tests/domain/test_lint.py` has a case for each rule listed above, showing a readable document is not told that an unreadable one, or something named in it, is missing.
- A test shows `about` for an intent includes another intent's unreadable document when a finding about the first was left out because of it.
- With `unreadable` empty, the tests that were there pass unchanged.
- `just check` passes.
