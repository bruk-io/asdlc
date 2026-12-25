---
kind: task
step: 2
delivers: [R1, R2, R3, R6, R7, R8, R9, R10, R12, R14]
depends: [01-judge-unreadable-documents]
size: 5
---
# Task: Report what cannot be read in the working tree

## What to build

Step 2 of `intent/unreadable-document-gives-a-finding/plan.md`. It delivers R1, R2, R3, R6 to R10, R12 and R14 of the spec beside this task. It uses the `unreadable` argument and finding that task `01-judge-unreadable-documents` builds.

It is a 5 because it changes what a reader returns, every caller of it, and two commands that write, which must refuse without leaving the checkout moved.

- In `src/asdlc/io/files.py`, `document_texts` catches the failure for one entry (`UnicodeDecodeError` or `OSError`) and returns `(texts, unreadable)`, the pairs as `library` takes them. It skips nothing itself.
- In `src/asdlc/cli.py`, pass the pairs on in `_library`, `_checked`, `_title_of` and `task_new`. In `document_check`, take the known slugs from the parsed documents and from the paths of the `unreadable` findings under `intent/<slug>/`, so an intent with nothing readable is still known (R10).
- In `src/asdlc/presentation/text.py`, add a function that words one `unreadable` finding, with its path and, when given, the ref it was read at. `_warn_of` prints those lines on stderr before its count. `_title_of` and `task_new`, which drop their findings today, print them too. `intent_close`, `spec_new` and `plan_new` get them through `_title_of`, printed once a run.
- `intent close` and `task new` also refuse here, in the same change that takes their traceback away. In `src/asdlc/domain/lint.py`, add a function that picks, from the findings, the unreadable documents of one intent: paths under `intent/<slug>/` for which `place` gives a kind. A `.#` lock file and a `notes.md` are never among them. Each command asks it after `_on_branch`, and on a refusal names the paths, exits 1, writes nothing and puts the checkout back with `_put_back`. `intent_close` has to read the documents once before `_start` for this. `task_new` must refuse before the `--step` check, which an unreadable `plan.md` would otherwise fail with exit 2.
- Update the callers of `files.document_texts` in `tests/io/test_files.py`, `tests/io/test_git.py` (which compares it with `git.document_texts_at`) and `tests/test_example.py`.
- A test of a file with no read permission skips when run as root.

A policy list that is not UTF-8, and `asdlc spec set`, belong to the intent `undecodable-policies-give-an-error`. Both change `_checked`, so build on whatever it has already done there.

## Done when

- `asdlc document check` on each of a dangling `.md` symlink, a `.md` file that is not UTF-8 and a directory named `.md` prints a finding with the path, exits 1 and shows no traceback.
- A fault in a readable document is printed in the same run.
- `document check <slug>` with a lone `intent.md` that is not UTF-8 reports it and exits 1, not 3.
- A dangling `.#intent.md` gives no output and exit 0.
- `tests/io/test_files.py` shows the reader hands back each case, including no read permission.
- `requirement list`, `spec new` and `intent close` name the unreadable path on stderr, and the lint hook's feedback names it for the intent it lints.
- `task new` and `intent close` with an unreadable document of the target's intent exit 1, name the path, write no file and leave the checkout on the branch it was on. A broken file in another intent does not make them refuse.
- The tests of `document check` that were there pass with their expected output unchanged.
- `just check` passes.
