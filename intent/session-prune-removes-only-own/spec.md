---
kind: spec
---
# Spec: Session start deletes any week-old asdlc-* entry in TMPDIR

## Requirements

### R1: Starting a session never removes a file or folder in `TMPDIR` that asdlc did not make

This holds whatever its name and age, including one at the path where the session's copy would go. It holds at startup, resume, fork and after `/clear`. A symbolic link there that asdlc did not make is not removed either.

### R2: Starting a session does not remove the copy that another open session is using

This holds however long that session has been open.

### R3: A session gets its own copy, first on its `PATH`, when its usual path holds something asdlc did not make

The script still prints nothing.

## Design

All of it is in `plugins/asdlc/scripts/install`, with tests in `tests/test_install.py`.

- The `find` line that removes `asdlc-*` entries more than a week old goes. The script removes no entry in `TMPDIR` but what this session's own earlier start put at its path. This meets R2 without having to tell whether another session is open. It also means that no left behind copy is removed, which is a proposal and not an answer to Q1 (C1).
- Each copy gets a marker file, `.asdlc-copy`, at its top, so that asdlc can tell its copy from another folder of the same name.
- A new copy is built in a folder that `mktemp -d` makes, named `asdlc-<session>.new.XXXXXX`, so nothing has to be removed first. Today the script removes whatever is at `asdlc-<session>.new`.
- The entry at `asdlc-<session>` is replaced only when it is a folder, not a link, and either holds the marker or has the layout earlier versions made: `bin/asdlc` is a link to `../venv/bin/asdlc`. The second case lets a session that started before this change be resumed or cleared.
- When something else is there, it is left alone, and the folder just built stays where it is and is the copy that goes on `PATH` (R3). The `/asdlc` pane looks for the copy at `asdlc-<session>` (`candidates` in `plugins/asdlc/hooks/model.ts`), does not run what is not asdlc, and goes on to `asdlc` on `PATH`. If that entry holds a runnable `bin/asdlc` of the user's own, the pane runs it, as it would today after a failed start.

The accepted spec `merged-changes-reach-installs` also changes this script: which environment the copy is made from. It does not change where the copy goes or what is removed from `TMPDIR`. It does remove unused folders under the plugin's data folder, which this spec does not cover.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Each session still gets its own copy of `asdlc`, first on its `PATH`. | As today, at `asdlc-<session>`. R3 covers a path that is taken. |
| The script prints nothing when it works. | Nothing added prints. A taken path (R3) is not a failure and prints nothing either. |

## Open questions from intent

### Q1: Should copies that ended sessions left behind still be removed, and after how long?
- answer: carried

To C1. The design removes none.

### Q2: How can the script tell that a session is still open?
- answer: carried

To C2. The design does not need to, as long as it removes no other session's copy.

### Q3: What should happen to copies already in `TMPDIR` that earlier versions of the script made?
- answer: carried

To C3. The design leaves them.

## Areas of concern

### C1: Copies that ended sessions left behind are never removed
- owner: Bruk Habtu

Each session leaves a whole environment in `TMPDIR`, and with the cleanup gone asdlc removes none of them. How much space that takes was not measured, and it depends on the machine whether anything else clears `TMPDIR`. Whether they should still be removed, and after how long, is open. Proposed: accept the pile-up in this work, because removing a copy safely needs C2 answered. A new requirement would be needed for the cleanup.

Decided 2026-12-25 by an agent in the owner's place: accept that left behind copies are no longer removed in this work, as proposed, and capture their cleanup as an intent of its own. Not taken: removing marked copies by age, which could remove the copy of a session still open and so break R2.

### C2: Nothing tells the script that another session is still open
- owner: Bruk Habtu

A folder's age does not say it: an open session does not change its copy. The hooks register a `SessionEnd` entry, so a session could remove its own copy as it ends. That was not tried: whether it runs when a session is killed, or what it does around `/clear` and resume, is not known. Also not tried: whether two open processes can share a session id. If they can, the second start replaces the copy of the first, as it does today, and R2 fails for that case.

Decided 2026-12-25 by an agent in the owner's place: add nothing to tell whether a session is open, since no other session's copy is removed. Two processes that share a session id count as one session, and replace the copy as today. Not taken: removing a session's copy from a `SessionEnd` hook, which was not tried.

### C3: Copies made by earlier versions stay where they are
- owner: Bruk Habtu

They hold no marker. They can only be recognised by their layout, and whether their sessions are still open is not known. Proposed: leave them, and say in the pull request that builds this that a person can delete `asdlc-*` folders from `TMPDIR` once no session is open. The same folder names are used by eval runs under `/tmp` (`asdlc-eval-*`, `new_folder` in `src/asdlc/io/evals.py`), so that advice has to tell them apart.

Decided 2026-12-25 by an agent in the owner's place: leave copies made by earlier versions where they are, and say in the pull request that builds this how to delete them, keeping them apart from `asdlc-eval-*`. Not taken: removing them by their layout, which could remove an open session's copy.
