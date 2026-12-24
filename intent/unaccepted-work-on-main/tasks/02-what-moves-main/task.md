---
kind: task
step: 2
delivers: []
size: 3
---
# Task: Decide what a command does to main

## What to build

Step 2 of the plan: `src/asdlc/domain/merge.py` (new), the words of each part of a command line in `src/asdlc/domain/shell.py`, and the destination of a bare push in `src/asdlc/io/git.py`. Nothing calls it yet.

It is a 3: a pure decision with many cases.

## Done when

- `just check` passes, and its output is in the pull request.
- `gh pr merge`, a `gh api` merge route and a GraphQL `mergePullRequest` are each said to merge, alone and inside a longer line.
- A push naming `main`, a bare push that goes to `main`, `--all` and `--mirror` are each said to move `main`, after `cd` or `git -C` too.
- A push of another branch, and a commit message that mentions merging, are not.
