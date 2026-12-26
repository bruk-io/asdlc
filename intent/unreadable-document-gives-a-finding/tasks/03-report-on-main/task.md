---
kind: task
step: 3
delivers: [R5, R11, R13]
depends: [01-judge-unreadable-documents, 02-report-in-working-tree]
size: 5
---
# Task: Report what cannot be read on main, and refuse to act

## What to build

Step 3 of `intent/unreadable-document-gives-a-finding/plan.md`. It delivers R5, R11 and R13 of the spec beside this task. It uses the `unreadable` argument from task `01-judge-unreadable-documents`, and the wording function and the function that picks an intent's unreadable documents from task `02-report-in-working-tree`.

It is a 5 because it changes the reader of main, the record a start decides from, and three refusals whose order matters for commands that switch, merge and push.

- In `src/asdlc/io/git.py`, `_texts` gives the failure for an object that is not UTF-8 in place of raising, and `document_texts_at` returns `(texts, unreadable)` as `files.document_texts` does, with paths from the prefix.
- In `src/asdlc/cli.py`, `_remote_library` passes the pairs to `library` and, through `_warn_of`, the lines name main's ref. That covers `task list`, `task show`, `measure list` and `measure show`. Where there is no repository with a main it reads the files, and names no ref.
- `read_start` puts the pairs in a new field `unreadable` of `build.Found` in `src/asdlc/domain/build.py`. `task_start` and `task_stop` parse `found.texts` with them.
- `start`, `resume` and `stop` in `build.py` refuse, with the paths and that they were read on main, when an unreadable document belongs to the target's intent. Ask this first after the checks that the remote and its main are there, so an unreadable `task.md` is not answered with "no task". A refusal comes before any switch, merge or push.
- These commands judge the documents on main, so an unreadable edit in the checkout alone does not make them refuse.

Tests: `tests/io/test_git.py` for the reader, `tests/domain/test_build.py` for the three refusals on plain data, and one command each in `tests/test_task_start.py`, `tests/test_task_stop.py` and `tests/test_cli.py`.

## Done when

- `asdlc task list` with a `.md` file on main that is not UTF-8 ends with no traceback and names the path and main's ref on stderr.
- `tests/domain/test_build.py` shows `start`, `resume` and `stop` each refuse for an unreadable document of the target's intent, and not for one of another intent or an entry that is not a document.
- `task start`, `task start --resume` and `task stop` that refuse for this exit 1, name the path, and have switched, merged and pushed nothing.
- `tests/io/test_git.py` shows the reader hands back the file that is not UTF-8 beside the texts of the others.
- `just check` passes.
