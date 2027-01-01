---
kind: task
step: 3
delivers: []
depends: [01-one-button-view]
size: 3
---
# Task: Print the items that wait for the owner

## What to build

The first of two pieces of step 3 of the plan: `asdlc branch list`, and the decisions it needs. An item is an open pull request against `main` whose branch adds asdlc documents. Task 04 builds `asdlc branch show`.

In `src/asdlc/io/github.py`, by REST:

- what `open_pulls` leaves out and an item needs: title, base branch, newest commit, and whether it comes from a fork. `open_pulls` has other callers, so they keep what they get now.
- the comments on a pull request, every page of them.

In `src/asdlc/domain/review.py` (new), on plain data:

- which open pull requests are items: base `main`, and a branch under `intent/`, `spec/`, `plan/`, `tasks/` or `close/`. `task/` and `change/` branches are not.
- whether an item is sent back: a comment whose last line is `asdlc: sent back <sha>` names its newest commit. A newer commit ends that.

In `src/asdlc/cli.py`, `asdlc branch list` reads once, asks `domain/review.py`, and prints each item's branch, kind, title and state. When GitHub gives no answer it says so and exits 1, and never prints an empty list. Shapes go in `presentation/data.py`, lines in `presentation/text.py`, and the command in the README's table.

Tests: `tests/domain/test_review.py` (new), `tests/io/test_github.py`, and `tests/test_review.py`, which task 02 also adds to. The stand-in `gh` in `tests/conftest.py` learns the new routes.

It is a 3. Listing is there to copy, and the new parts are a route, two decisions and a command.

## Done when

- `just check` passes, and its output is in the pull request.
- `tests/domain/test_review.py` has a case for each kind of branch that is an item, for `task/`, `change/` and another base, and for a sent-back item before and after a new commit.
- With `gh` failing, `asdlc branch list` exits 1, prints nothing on stdout and says why on stderr.
- With no item open, it prints nothing and exits 0.
- After the command, the files, the checked-out branch and the local branches are as they were.
