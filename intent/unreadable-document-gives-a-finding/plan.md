---
kind: plan
---
# Plan: An unreadable .md under intent/ ends in a Python traceback

## Files that change

- src/asdlc/domain/documents.py
- src/asdlc/domain/lint.py
- src/asdlc/domain/build.py
- src/asdlc/io/files.py
- src/asdlc/io/git.py
- src/asdlc/presentation/text.py
- src/asdlc/cli.py
- tests/domain/test_lint.py
- tests/domain/test_build.py
- tests/presentation/test_text.py
- tests/io/test_files.py
- tests/io/test_git.py
- tests/test_cli.py
- tests/test_task_start.py
- tests/test_task_stop.py
- tests/test_example.py
- tests/conftest.py

## Order of work

### Step 1: Judge unreadable documents in lint

Groundwork for steps 2 and 3. No command's output changes yet.

In `src/asdlc/domain/lint.py`, `lint`, `library` and `library_under_policies` take an optional `unreadable`: `(path from root, reason)` pairs of plain strings. The reasons tell apart at least a dangling symlink, a directory, a file that is not UTF-8 and one the person may not open.

- `library` makes one `Finding` with rule `unreadable` for each pair, with a message that says why. Such a path gets no other finding of its own, not even `place`. A dangling symlink whose file name starts `.#` makes none, and counts for nothing below.
- The rules between documents take an unreadable document as there and judge nothing about its contents. Go through each that asks whether something exists: `chain` (spec, plan, closed, task and task plan), `parent`, `child`, `replaces`, `retires`, `delivers` (on plans and tasks, also into another intent), `step`, `depends`, and the `coverage` finding "no task was cut from", which is left out when any `task.md` of that intent is unreadable. A path is mapped to its intent, kind and task with `place` from `src/asdlc/domain/documents.py`.
- When a rule leaves out a finding because of an unreadable document, that document's finding records the slug of the intent the finding was about, in a new field of `Finding` in `documents.py`, `concerns`, empty by default. `about` picks a finding whose path is the intent's or whose `concerns` names it. `data.finding` lists its keys, so the JSON does not change.

Unit tests go in `tests/domain/test_lint.py`.

### Step 2: Commands that read the working tree report what they cannot read
- delivers: R1, R2, R3, R6, R7, R8, R9, R10, R12, R14

In `src/asdlc/io/files.py`, `document_texts` catches the failure for one entry (`UnicodeDecodeError` or `OSError`) and returns `(texts, unreadable)`, the pairs as step 1 takes them. It skips nothing itself.

In `src/asdlc/cli.py`, pass the pairs on in `_library`, `_checked`, `_title_of` and `task_new`. In `document_check`, take the known slugs from the parsed documents and from the paths of the `unreadable` findings under `intent/<slug>/`, so that an intent with nothing readable is still known.

Add to `src/asdlc/presentation/text.py` a function that words one `unreadable` finding, with its path and, when given, the ref it was read at. `_warn_of` prints those lines on stderr before its count. `_title_of` and `task_new`, which drop their findings today, print them too, and `intent_close`, `spec new` and `plan new` get them through `_title_of`, printed once a run.

`intent close` and `task new` change something, so they also refuse here, in the same step that takes their traceback away. Add to `src/asdlc/domain/lint.py` a function that picks, from the findings, the unreadable documents of one intent: paths under `intent/<slug>/` for which `place` gives a kind. `.#` lock files never appear, since step 1 makes no finding of them, and nor does a `notes.md`. Each command asks it after `_on_branch`, which is where it reads today, and on a refusal names the paths, exits 1, writes nothing and puts the checkout back with `_put_back`. `intent_close` has to read the documents once before `_start` for this, and `task new` must refuse before the `--step` check, which an unreadable `plan.md` would otherwise fail with exit 2.

Update the callers of `document_texts` in `tests/io/test_files.py`, `tests/io/test_git.py` and `tests/test_example.py`, and add tests in `tests/io/test_files.py`, `tests/presentation/test_text.py` and `tests/test_cli.py`.

### Step 3: Commands that read main report what they cannot read
- delivers: R5, R11, R13

In `src/asdlc/io/git.py`, `_texts` gives the failure for an object that is not UTF-8 in place of raising, and `document_texts_at` returns `(texts, unreadable)` as `files.document_texts` does, with paths from the prefix.

In `src/asdlc/cli.py`, `_remote_library` passes the pairs to `library` and, through `_warn_of`, the lines name main's ref. That covers `task list`, `task show`, `measure list` and `measure show`. Where there is no repository with a main it reads the files, and names no ref.

`read_start` puts the pairs in a new field of `build.Found` in `src/asdlc/domain/build.py`, `unreadable_documents`: `unreadable` there already holds what git said when it could not list the uncommitted changes. `task_start` and `task_stop` parse `found.texts` with them. `start`, `resume` and `stop` refuse, with the paths and that they were read on main, when the function from step 2 finds an unreadable document of the target's intent. Ask it first after the checks that the remote and its main are there, so that an unreadable `task.md` is not answered with "no task". A refusal comes before any switch, merge or push.

Tests: `tests/io/test_git.py` for the reader, `tests/domain/test_build.py` for the three refusals on plain data, and one command each in `tests/test_task_start.py`, `tests/test_task_stop.py` and `tests/test_cli.py`.

### Step 4: Reads of one document raise no traceback
- delivers: R4

Some places read one document outside the two readers.

- `_record_start` and `read_start` in `src/asdlc/cli.py` call `files.read_text` only to ask whether a document is there. Ask that without decoding it, with a new `files.has_file`, so a `task.md` or `intent.md` that is not UTF-8, or may not be opened, counts as there.
- `read_start` asks the same of `origin/tasks/<slug>` through `git.file_at`, which decodes. Use `git.documents_on`, which lists names only.
- `eval_new` reads a `task.md` at the start commit with `git.file_at`. Read it through a function in `src/asdlc/io/git.py` that hands back that it could not be decoded, and fail with the path and the commit. `file_at` itself keeps what it does, since a `None` for the checks file would read as no file.

Then run each command R4 names on the three cases and a file with no read permission, in `tests/test_cli.py`, `tests/test_task_start.py` and `tests/test_task_stop.py`. `asdlc spec set` is not touched (see the intent `undecodable-policies-give-an-error`).

## Risks

- The riskiest step is 1. A rule between documents that is missed gives a readable document a false "missing" finding (C3), and one that is silenced too widely hides a real fault, against R9. With `unreadable` empty, every rule has to judge as it does today.
- C1: an entry that is not a document is reported too, and only a dangling symlink named `.#...` is passed over. A `.#...` file that can be read is linted as before.
- C2: the refusal covers the intent acted on only. A requirement replaced or a closing held in another unreadable file is not seen, and the command warns. `task start` and `task stop` judge the documents on main, so an unreadable edit in the checkout alone does not make them refuse.
- `undecodable-policies-give-an-error` changes `_checked` too. Whichever is built second builds on the first.
- `intent new`, `spec new` and `plan new` write with `files.write_new`, which follows a dangling symlink at the path it writes. That is a write and not a read, and this plan leaves it as it is.
- A test of a file with no read permission cannot fail a read when run as root, so it has to skip there.

## Proof

- R1, R2, R3: `tests/test_cli.py`, `document check` on each of the three entries ends with a finding and no traceback.
- R4: `tests/test_cli.py`, `tests/test_task_start.py` and `tests/test_task_stop.py`, each command R4 lists on the three cases ends without a traceback.
- R5: `tests/io/test_git.py` for the reader and `tests/test_cli.py` for `task list`, with a file on main that is not UTF-8.
- R6: `tests/domain/test_lint.py` for each reason, and `tests/io/test_files.py` that the reader hands back each case, including no read permission.
- R7: `tests/test_cli.py`, `document check` exits 1.
- R8: `tests/test_cli.py`, a fault in a readable document is printed beside the `unreadable` finding.
- R9: the tests of `document check` that are there pass with their expected output unchanged, and `just check` passes on `examples/claims`.
- R10: `tests/test_cli.py`, `document check <slug>` with a lone `intent.md` that is not UTF-8 reports it and exits 1, not 3.
- R11: `tests/presentation/test_text.py` for the wording, and `tests/test_cli.py`, stderr names the path for `requirement list`, `spec new` and `intent close`, names main for `task list`, and the lint hook's feedback names it.
- R12: `tests/domain/test_lint.py` and `tests/test_cli.py`, a dangling `.#intent.md` gives no output and exit 0.
- R13: `tests/domain/test_build.py` for `start`, `resume` and `stop`, and `tests/test_cli.py` for `task new` and `intent close`: exit 1, the path named, no file written and the checkout on the branch it was on. A broken file in another intent does not refuse.
- R14: `tests/domain/test_lint.py`, one case for each rule step 1 lists, including that `about` for the intent includes the unreadable document of another.
