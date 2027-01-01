---
kind: task
step: 3
delivers: []
depends: [02-document-marks, 03-branch-list]
size: 5
---
# Task: Print one item with its documents, findings and checks

## What to build

The second of two pieces of step 3 of the plan: `asdlc branch show <branch>`. Task 03 built the list, `src/asdlc/domain/review.py` and the reading of comments. Task 02 built the spans.

- In `src/asdlc/io/github.py`, read one pull request in full by REST, for whether GitHub says it can be merged. `check_runs` is there for its checks.
- In `src/asdlc/io/git.py`, add a fetch of `pull/<number>/head` that writes no branch, the diff of one file from where the branch left `main`, and the names of the skills at a commit, which the lint of a spec's policies needs.
- In `src/asdlc/domain/review.py`, decide why an item cannot be merged: it is a draft, it conflicts with `main`, or a check's latest run failed or has not finished. GitHub works out whether a pull request conflicts after it is asked, so "not known yet" is an answer of its own, and it is not "can be merged".
- In `src/asdlc/cli.py`, `asdlc branch show <branch>` prints the item's commit, each document in it, the spans of each, what changed from `main` when it revises an accepted document, the findings, the checks, the comments, and the reasons it cannot be merged. Read the documents at the pull request's commit. Lint them with `library_under_policies` and `about` from `src/asdlc/domain/lint.py`.

When GitHub gives no answer, say so and exit 1. Add the command to the README's table.

Tests: `tests/domain/test_review.py`, `tests/io/test_git.py`, `tests/io/test_github.py`, and `tests/test_review.py`.

It is a 5. It joins git, GitHub, lint and the spans in one answer, and the commit it reads may be on no local branch. It is what is left of step 3 after the list was taken out. Splitting it again would leave a command that answers half of what the view needs.

## Done when

- `just check` passes, and its output is in the pull request.
- On a `tasks/` item, the command gives every task in it. On a revision, it also gives what changed from `main`.
- An item with a fault in a document gives the finding `asdlc document check` gives.
- `tests/domain/test_review.py` has a case for each reason an item cannot be merged, for a check that failed and then passed on a later run, and for an answer GitHub has not worked out yet.
- A pull request from a fork is read.
- After the command, the files, the checked-out branch and the local branches are as they were.
- A branch that is no item exits 3 and says so.
