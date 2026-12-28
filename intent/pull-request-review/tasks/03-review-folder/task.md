---
kind: task
step: 3
delivers: [R4, R5]
depends: [01-try-the-reviewers-command]
size: 5
---
# Task: Build the review folder from the reviewed commit

## What to build

This is all of step 3 of `intent/pull-request-review/plan.md` (R4 and R5 in the spec beside it): steps 3 and 4 of the spec's design, up to the folder. No command yet. Read `docs/review-isolation.md` first: the renaming below rests on what it found.

**Decisions, `src/asdlc/domain/review.py` (new), pure.**

- From a branch name and the paths on `main` and at the head, which documents go in `accepted/` and `proposed/`, and whether there is a spec or plan to compare with. `accepted/` is read from the remote's `main`: `REVIEW.md` and, for a branch named for an intent, its `intent.md`, `spec.md` and `plan.md`, and for a task branch its `task.md` as well. A `plan.md` the pull request adds or changes goes in `proposed/`. The branch names are those in the docstring of `src/asdlc/domain/guard.py`; a branch the loop does not name has no intent.
- The name each head path is written under in `head/`: every `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` and `.claude`, matched without regard to case, is renamed (`CLAUDE.md.under-review`, `dot-claude`). Give the table from each written path back to the repository's path.
- The refusal when two repository paths map to the same written path, compared without regard to case, file against file or file against folder. That covers paths that differ only in case, and a tree that holds a name beside its renamed form (`CLAUDE.md` and `CLAUDE.md.under-review`, or `.claude/` and `dot-claude/`).

**Reading and writing, `src/asdlc/io/review.py` (new).** It imports nothing from `domain`.

- List the tree at a commit with its modes, and read blobs as bytes, with `git ls-tree` and `git cat-file`, never `git archive` or a checkout, so no `.gitattributes` applies.
- Write `diff.patch` from the merge base with `--text --no-textconv --no-ext-diff --no-renames`.
- Write the files. A symbolic link is written as a text file holding its target. Refuse a path that would leave the folder. Name a submodule and do not follow it.
- `new_folder`, `remove_folder`, `file_bytes` and `write_files` in `src/asdlc/io/evals.py` already do part of this.

**Tests.** `tests/domain/test_review.py` (new) on plain data, for each decision and refusal. `tests/io/test_review.py` (new) on a real repository, with `export-ignore`, `export-subst`, `-diff`, a symbolic link and a `CLAUDE.md` in the branch.

It is a 5 for the several ways a tree can differ from what gets written. It is not split: the decisions and the writing meet at one shape, the table of written paths, which is easier to settle in one task than across two.

## Done when

- Each kind of branch gets the documents R4 names, and a branch with no spec or plan on `main` is said to have nothing to compare with.
- Instruction files and `.claude` are renamed whatever their case, and the table maps each written path back.
- Two paths that would be written to one are refused, in each of the cases above.
- The folder holds `diff.patch` and every file of the commit under `head/` with its own bytes, whatever `.gitattributes` say; a link is a text file, a submodule is named, and nothing is written outside the folder.
- The unit and io tests above are there, and `just check` passes.
