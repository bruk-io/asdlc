---
kind: task
step: 4
delivers: [R4]
depends: [02-report-in-working-tree, 03-report-on-main]
size: 3
---
# Task: Raise no traceback on reads of one document

## What to build

Step 4 of `intent/unreadable-document-gives-a-finding/plan.md`. It delivers R4 of the spec beside this task. It deals with the reads of one document outside the two readers, and then tries every command R4 names, so it needs tasks `02-report-in-working-tree` and `03-report-on-main`.

- `_record_start` and `read_start` in `src/asdlc/cli.py` call `files.read_text` only to ask whether a document is there. Ask that without decoding it, with a new `files.has_file` in `src/asdlc/io/files.py`, so a `task.md` or `intent.md` that is not UTF-8, or may not be opened, counts as there.
- `read_start` asks the same of `origin/tasks/<slug>` through `git.file_at`, which decodes. Use `git.documents_on`, which lists names only.
- `eval_new` reads a `task.md` at the start commit with `git.file_at`. Read it through a function in `src/asdlc/io/git.py` that hands back that it could not be decoded, and fail with the path and the commit. `file_at` itself keeps what it does, since a `None` for the checks file would read as no file.
- Then run each command R4 names on a dangling symlink, a file that is not UTF-8, a directory and a file with no read permission, in `tests/test_cli.py`, `tests/test_task_start.py` and `tests/test_task_stop.py`. The permission case skips when run as root.
- `asdlc spec set` is not touched (see the intent `undecodable-policies-give-an-error`).

## Done when

- Each command R4 lists ends without a traceback on a dangling `.md` symlink, a `.md` file that is not UTF-8 and a directory named `.md`.
- The same holds for a file with no read permission.
- `asdlc eval new` on a start commit whose `task.md` is not UTF-8 fails with the path and the commit, and shows no traceback.
- `just check` passes.
