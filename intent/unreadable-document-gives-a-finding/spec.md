---
kind: spec
---
# Spec: An unreadable .md under intent/ ends in a Python traceback

## Requirements

### R1: `asdlc document check` does not end in a traceback on a dangling symlink named `.md` under `intent/`

The case is a link such as `intent/<slug>/.#intent.md`, as an Emacs lock file leaves.

### R2: `asdlc document check` does not end in a traceback on a `.md` file under `intent/` that is not UTF-8

### R3: `asdlc document check` does not end in a traceback on a directory named `.md` under `intent/`

### R4: No other command ends in a traceback in those three cases when it reads a document from the files

This holds for every command that does. They are:

- `asdlc requirement list`, `asdlc requirement show`, `asdlc intent list`, `asdlc intent show` and the lint hook, `asdlc hook run lint`
- `asdlc task new` and `asdlc intent close`
- `asdlc spec new` and `asdlc plan new` when they are given no `--title`
- `asdlc task list` and `asdlc task show` where there is no repository with a main
- `asdlc intent new`, `asdlc task start` and `asdlc task stop`, which each look for one document in the checkout

`asdlc spec set` is left to the intent `undecodable-policies-give-an-error`.

### R5: A command that reads the documents on `main` does not end in a traceback on a `.md` file there that is not UTF-8

`asdlc task list` is one such command.

### R6: `asdlc document check` reports a document it cannot read, with its path

A document here is a path asdlc takes as one, such as `intent/<slug>/spec.md`. It cannot be read when it is not UTF-8, is a dangling symlink or a directory, or the person may not open it. What happens to any other `.md` entry is Q1.

### R7: `asdlc document check` exits 1 when a document cannot be read

### R8: A document that cannot be read does not stop the others being linted

A fault in a readable document is printed in the same run.

### R9: Where every `.md` entry under `intent/` can be read, `asdlc document check` prints what it prints today

### R10: `asdlc document check <slug>` checks an intent that has a document it cannot read

This holds when none of the intent's documents can be read, as with a lone `intent.md` that is not UTF-8. The command reports them as R6 says and exits 1. It does not answer that there is no such intent.

### R11: A command other than `asdlc document check` that cannot read a document names its path

This holds for a document read from the files and one read from main, and the message says when it was main. It is printed on stderr, and by commands that print no warning about findings today, such as `asdlc task new` and `asdlc intent close`. The lint hook names the path in its feedback, for a document of the intent it lints. It does not change what the command does otherwise, which is C2.

## Design

Both readers of the documents decode every `.md` entry and let a failure through. `document_texts` in `src/asdlc/io/files.py` calls `read_text` on whatever `rglob` finds. `_texts` in `src/asdlc/io/git.py` calls `decode` on what `git cat-file` prints.

- Each reader catches the failure for the one entry and hands back, beside the texts, the path and the reason as plain values. `io` decides nothing about them.
- `library` and `library_under_policies` in `src/asdlc/domain/lint.py` take those pairs and make a `Finding` of each one that is to be reported, under a new rule, `unreadable`. `about` already picks findings by path, so a check of one intent includes its own.
- `document_check` in `src/asdlc/cli.py` builds the slugs it knows from the documents it could parse, and answers `no intent` with exit 3 before `about` is reached. It takes them from the paths of the `unreadable` findings too (R10).
- `src/asdlc/cli.py` passes the pairs from `io` to `domain` wherever it calls either reader: `_library`, `_checked`, `_title_of`, `_remote_library`, `read_start` and the other callers of `library`.
- `_record_start` and `read_start` also call `files.read_text` on one document to ask whether it is there, and `read_start` and `eval new` read one at a ref through `git.file_at`. None of these lets a decoding failure through.
- A command that reads the documents prints the path of each `unreadable` finding on stderr, and for main the ref it was read at (R11). `_title_of` and `task new` drop their findings today, and keep these. The warning the listing commands print gives only a count and points at `document check`, which reads the working tree and so never names a file that is unreadable only on main.
- No new exit status, and nothing new on stdout but the finding. It goes through `document check` and the lint hook, and is counted in the warning the listing commands already print.

A policy list that is not UTF-8, and `asdlc spec set`, belong to the intent `undecodable-policies-give-an-error` and are not changed here. Both intents meet `_checked`, so whichever is built second builds on the first.

The traceback was reproduced on `main` through `asdlc hook run lint`, which reads as `document check` does, for a dangling symlink, a file that is not UTF-8, a directory and a file with no read permission. R5, R10 and R11 come from reading the code and were not reproduced.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Documents that can be read are still linted as before. | R8 and R9. What a readable document is told when one beside it cannot be read is C3 |

## Open questions from intent

### Q1: Which of these entries should be passed over in silence, and which reported?
- answer: carried

Neither the intent nor the code says. Carried to C1.

### Q2: What exit status does a document that cannot be read give?
- answer: answered

From the code: a finding makes `asdlc document check` exit 1, and an unreadable document is something found wrong (R7). The listing commands warn about findings and keep their own exit status. An entry that C1 decides to pass over changes no exit status.

## Areas of concern

### C1: Which entries are passed over and which reported is not decided
- owner: asdlc-loop

This settles R6 only for paths that are documents. It leaves open a dangling lock file such as `.#intent.md`, a `notes.md` that is not UTF-8 and a directory named `x.md`. A readable file at any of these names is reported today as `not a document`, so reporting them is consistent with that. A lock file, though, is there only while someone is editing, and a finding about it asks the reader to fix nothing. I would pass over a dangling symlink whose name starts `.#`, and report the rest with their paths.

### C2: A command that changes something may act as though an unreadable document were absent
- owner: asdlc-loop

The commands work out state from the documents they could read, and only warn about findings. Without its `closed.md`, a closed intent reads as open, so `asdlc task start` could start one of its tasks. Without a `spec.md`, the requirements it replaces read as in force again. Today the traceback stops these commands. I would have a command that acts refuse when a document cannot be read, and let a command that only lists warn.

### C3: A readable document may be told its neighbour is missing
- owner: asdlc-loop

If `intent.md` cannot be read and lint treats it as absent, a `closed.md` beside it is told it needs its `intent.md`, and other rules between documents may do the same. The file is there, so the finding would mislead. I would have the rules between documents count an unreadable document as present and judge nothing about its contents.
