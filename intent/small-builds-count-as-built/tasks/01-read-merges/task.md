---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Read each merge's subject with its files

## What to build

Plan step 1, groundwork for steps 2 and 5.

In `src/asdlc/io/git.py`, add `merges(root, ref)`: for each merge commit on the ref's first-parent line, a pair of the merge's subject and the files it brought in or removed. It asks git once, with the flags `merged_files` there uses (`--diff-merges=first-parent`, `--no-renames`, `--name-only`, `core.quotePath=false`) and the subject in the format. Leave `merge_subjects` and `merged_files` as they are for their present callers. `io` hands back plain values and decides nothing.

Test it in `tests/io/test_git.py` on a real repository.

## Done when

- `git.merges` gives one pair of subject and files for each merge commit on the ref's first-parent line, from one call to git.
- A test shows that a merge which brought one file under `intent/` and one outside it gives its subject and both files.
- `merge_subjects` and `merged_files` are unchanged.
- `just check` passes, and its output is in the pull request.
