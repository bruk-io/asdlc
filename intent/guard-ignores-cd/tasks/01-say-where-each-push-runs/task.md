---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Say where each push of the second reading runs, or that it cannot be told

## What to build

The first part of step 1 of `intent/guard-ignores-cd/plan.md`: where each push runs on a line whose commands follow one another. What ends a `cd` (parentheses, `$(...)`, here-documents, functions, pipelines, background jobs, groups) is task `02-end-a-cd-where-it-ends`. It is groundwork: the hook does not read the new fields yet. It is a 5 because it adds five facts about each push to a hand-written shell reader, where a wrong `at` can later drop the judging of a push.

It starts from the code of `intent/push-behind-shell-syntax-seen`, so both of that intent's tasks are on `main` before this is built. All names here are in `src/asdlc/domain/shell.py`. `push_folders`, `_read_commands`, `_read_word`, `_add_push` and `_Push` were taken from pull request 530, which was open when this was cut: read them as `main` has them.

Only the second reading changes. `parts` and `push_folder` answer as before, and so does `push_folders`, apart from a push that the rule on `$(...)` and backquotes, in the paragraph after the list below, makes readable.

Add a public function, `read_pushes(command: str) -> tuple[Push, ...]`, that gives every push of the second reading, a lone plain one included, and never raises. `push_folders` takes the second reading from it. `Push` is `_Push` made public. It holds `dash_c`, the push's own `git -C` (what `_Push` calls `folder`), and `plain`, and to these add:

- `folder`, where it runs: what the `cd`s before the push and then its own `git -C` add up to. A relative folder is taken from the one before it. A `cd` with no folder goes to `~`.
- `written`, the folder as the last `cd`, `pushd`, `popd` or `git -C` wrote it (`popd` itself, which names none).
- `unknown`, true when the folder cannot be worked out: it is written with `$` or a backquote, it is `cd -`, or `pushd` or `popd` came before. A relative folder after an unknown one is unknown too. A `cd` or `git -C` to a path that starts with `/` or `~` is known again.
- `moved`, true when a `cd`, `pushd` or `popd` changed where it runs.
- `at`, where its `push` word starts in the line as given, or nothing when that cannot be told.

An unquoted `$(...)` or backquoted command after `cd` or `git -C`, spaces and operators included, stays one word, so `` git -C `git rev-parse --show-toplevel` push `` is a push with an unknown folder. The commands inside `$(...)` are still read, and what is inside backquotes is not read for pushes.

## Done when

- `read_pushes` gives each push of the second reading with `dash_c`, `plain`, `folder`, `written`, `unknown`, `moved` and `at` as above.
- `tests/domain/test_shell.py` shows, through `read_pushes`, the folder for `cd` followed by `&&`, `;` and a new line, a relative folder, `~`, `cd` alone and `git -C` after `cd`.
- Tests show each unknown folder, a relative folder after an unknown one, and a later absolute `cd` that is known again.
- Tests show `at` for a push after `cd`, on a later line and in a here-document.
- A test shows `` git -C `git rev-parse --show-toplevel` push `` is a push with an unknown folder.
- The tests of `push_folder`, `parts` and `push_folders` that were there before, and `tests/domain/test_merge.py`, pass unchanged.
- `just check` exits 0.
