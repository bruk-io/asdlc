---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R6]
size: 3
---
# Task: Read the changed files and the documents on a ref by NUL-separated names

## What to build

Step 1 of `intent/guard-reads-non-ascii-names/plan.md`. Git's default `core.quotePath` prints a name with a byte outside ASCII in double quotes with escapes, so it no longer starts with `intent/` and `rule` in `src/asdlc/domain/guard.py` does not take it for a document.

In `src/asdlc/io/git.py`:

- Add a private function that splits the bytes git prints with `-z` on NUL, drops the empty field at the end, and decodes each name as UTF-8 with `errors="replace"`.
- Put the quoting of one name in a function of its own, which that function calls (a later task uses it for `commits`). A name that is all ASCII and holds a character below 0x20, DEL (0x7f), a double quote or a backslash is given wrapped in double quotes, so that it does not start with `intent/`, as git's quoting does today. Every other name is given as it is.
- `changed_since` runs `git diff --name-only --no-renames -z <ref>...<branch>`, and `documents_on` runs `git ls-tree -r --name-only -z <ref> -- intent`. Both read bytes, through `subprocess.run` without `text=True` and not through `_git`, pass the output to the new function, and go on giving nothing when git exits non-zero. `documents_on` no longer splits a name at a space. The signatures do not change, and neither do `src/asdlc/cli.py` and `src/asdlc/domain/guard.py`.

Tests in `tests/io/test_git.py`, on a real repository. A name that is not UTF-8 is put in the index with `git update-index --add --cacheinfo` and a `\udcff` in the name, as `test_changes_leave_out_a_path_that_is_not_utf_8` does, since not every file system can hold one.

Tests in `tests/test_cli.py`. The first two commit `intent/claims/tasks/01-endpoint/task.md` on `main` and then work on `task/claims/01-endpoint`. Without that `task.md`, `rule` denies every path on the branch and the tests pass without the fix.

- `branch check` on that branch, which changes `intent/claims/noté.md` along with code.
- `hook run guard`, through `guard_hook`, on a push of the same branch.
- `branch check` on an `archive/` branch that removes a document with a non-ASCII name that is on `main`.

A test in `tests/test_task_stop.py`: from the `started` fixture, a commit that changes `intent/claims/noté.md` along with code.

The intent `guard-refuses-when-diff-fails` also changes `changed_since`. Neither needs the other first, and whichever is built second is built on the first.

## Done when

- `changed_since` and `documents_on` give `intent/claims/noté.md`, a name with a space, and `intent/claims/noté"x.md` as they are.
- Both give a name that is not UTF-8 with its `intent/` prefix and U+FFFD for the byte.
- Both give ASCII names under `intent/` that hold a double quote, a backslash, a newline or DEL (0x7f) wrapped in double quotes.
- In the `branch check` test, it prints a `deny` line for `intent/claims/noté.md` and exits 1.
- In the hook test, the push is denied and the reason names `intent/claims/noté.md`.
- In the `archive/` test, `branch check` prints a `mark` line for the removed document and exits 0.
- In the `task stop` test, it exits 1 with the guard's refusal.
- `just check` passes with no existing test changed.
