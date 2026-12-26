---
kind: task
step: 3
delivers: [R5]
depends: [01-changed-files-and-documents-on-nul, 02-commits-on-nul]
size: 3
---
# Task: Decode the other names task stop reads with replacement

## What to build

Step 3 of `intent/guard-reads-non-ascii-names/plan.md`. `asdlc task stop` reads names in more places than `changed_since`, `documents_on` and `commits`, and each must get through a name that is not UTF-8. In `src/asdlc/io/git.py`, each of these reads bytes and decodes with `errors="replace"`:

- `document_texts_at`: the `ls-tree -r -z` listing. It already reads each text by its object id through `_texts`, so a replaced name keeps its text. The text is decoded as it is today.
- `uncommitted`: what `git status --porcelain -z` prints, and its stderr.
- `conflicts`: what `git diff --name-only --diff-filter=U` prints.
- `merge`: run git with `capture_output=True` and without `text=True`. It returns only whether git exited 0, so what git prints is never decoded.

Tests in `tests/io/test_git.py` put a name that is not UTF-8 in the index with git plumbing, since not every file system can hold one. The conflicted entry for `conflicts` is put at stages 1, 2 and 3 with `git update-index --index-info`. The `merge` test merges two branches that add the same name with different text. On macOS the file system refuses such a name during the merge, and git 2.56 prints the raw bytes of the name on stderr.

A test in `tests/test_task_stop.py`: from the `started` fixture, the task branch's commit adds code and a document under `intent/claims/` whose name is not UTF-8, by `git update-index --add --cacheinfo`. Mark the entry with `git update-index --skip-worktree`, so `git status` does not report a file that was never written and the run reaches the guard. It needs what the two earlier tasks build: `changed_since` and `commits` getting through such a name.

## Done when

- `document_texts_at` gives a document whose name is not UTF-8, with its text.
- `uncommitted` lists a staged entry with such a name that has no file.
- `conflicts` lists a conflicted entry with such a name.
- `merge` of the two branches gives False and raises nothing.
- In the `task stop` test, it exits 1 with the guard's refusal and `ran_without_traceback` passes.
- `just check` passes with no existing test changed.
