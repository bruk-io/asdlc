---
kind: task
step: 2
delivers: [R2]
depends: [01-cover-the-spelled-path]
size: 3
---
# Task: Read the changed paths from git as they are

## What to build

Step 2 of the plan in `intent/eval-bracket-paths-match/plan.md`. `asdlc eval new` drafts `may_change` from the paths `changes_between` in `src/asdlc/io/git.py` gives it. Git quotes and escapes a path that holds a double quote, a backslash or a control character, even with `core.quotePath=false`, so the entry written is not the file's path.

In `changes_between`, run `git diff --no-renames --name-status` with `-z` and read the output as bytes, so it does not go through `_git`, which reads text and translates line endings. The output is a status letter and a path, each ended by a NUL. Split it on NUL, take the fields in pairs, decode each path as UTF-8 and leave out a pair whose path does not decode. It still returns `(status letter, path)` pairs, and an empty tuple when git fails. Its one caller is `asdlc eval new` in `src/asdlc/cli.py`, which needs no change.

`drafted` and `written` in `src/asdlc/domain/evals.py` keep each path as it is, as C2 of the spec decided, and need no change.

In `tests/io/test_git.py`, add a test on the `repository` fixture that commits files whose names hold square brackets, a double quote, a backslash and a tab, and checks that `changes_between` gives each name exactly. Add a second test for a path that is not UTF-8, beside an ordinary file: only the ordinary file is given. macOS will not make such a file on disk, so build that commit in the index, with `git update-index --add --cacheinfo` and `git commit`.

In `tests/domain/test_eval_cases.py`, add a test that a case drafted by `drafted` from a `Merged` whose `changed` holds those names, then written with `written` and read back with `read`, has each name in `may_change` and none of them outside it, by `outside`. A name with square brackets is within its own entry only once `01-cover-the-spelled-path` is built, which is why this task depends on it.

## Done when

- A test in `tests/io/test_git.py` checks that `changes_between` gives names holding square brackets, a double quote, a backslash and a tab exactly.
- A test in `tests/io/test_git.py` checks that a path that is not UTF-8 is left out and the ordinary file beside it is given.
- A test in `tests/domain/test_eval_cases.py` checks that a case drafted with those names, written and read back, has each in `may_change` and none outside it.
- `changes_between` still returns an empty tuple when git fails.
- `just check` exits 0.
