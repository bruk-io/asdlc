---
kind: task
step: 4
delivers: [R15]
depends: [04-branch-show, 05-branch-comment]
size: 3
---
# Task: Merge an item from asdlc, behind the merge gate

## What to build

The second of two pieces of step 4 of the plan: `asdlc branch set <branch> --merged --commit <sha>`, and the gate that stops Claude from running it without a person's grant. The two land in this one pull request. The command must not reach `main` without the gate.

- In `src/asdlc/io/github.py`, add the merge: a `PUT` to the pull request's merge route, with the commit as `sha` and `merge_method=merge`. GitHub refuses it when the branch has moved.
- In `src/asdlc/domain/review.py`, refuse a commit that is not the item's newest, `--merged` without `--commit`, `--merged` with `--message` or `--sent-back`, and every reason task 04 gives for an item that cannot be merged.
- In `src/asdlc/cli.py`, add the two flags to the command task 05 built. What GitHub says when it refuses, such as a rule of the repository, is passed on.
- In `src/asdlc/domain/merge.py`, `act` reads `asdlc branch set` with `--merged` as `Act.MERGE`, wherever `asdlc` is among the words, so `uv run asdlc` and a path to `asdlc` are caught as well. It also catches any shorter spelling of the flag that click takes.

`plugins/asdlc/scripts/run-gate` does not change. When it cannot run `asdlc`, it refuses a command in which it finds `merge`, and the flag holds that word.

Tests: `tests/domain/test_merge.py`, `tests/domain/test_review.py`, `tests/io/test_github.py`, `tests/test_review.py`, and `tests/test_gate.py` with a broken install. Use the stand-in `gh`, and merge no real pull request.

It is a 3. Each part has one to copy, and the risk is in the gate, which the tests cover.

## Done when

- `just check` passes, and its output is in the pull request.
- The request sent holds the commit and `merge_method=merge`.
- With a commit that is not the newest, nothing is merged, and the command says the branch has moved and exits 1.
- `tests/domain/test_merge.py` has the command with and without `uv run`, by path, and with its flags in another order, and each is a merge. The same command with only `--message` is not.
- `tests/test_gate.py` shows the command refused without a grant, and refused when the install is broken.
- When GitHub refuses the merge, its words are on stderr and the command exits 1.
