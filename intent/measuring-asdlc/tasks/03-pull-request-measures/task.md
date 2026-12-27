---
kind: task
step: 3
delivers: [R4, R6, R7, R8]
depends: [02-git-measures]
size: 5
---
# Task: Build, Test and Deploy measures, from pull requests

## What to build

Step 3 of the plan: closed and merged pull requests with timelines, reviews and check runs in `src/asdlc/io/github.py`, tested on recorded answers in `tests/io/test_github.py`, and the remaining functions in `domain/measures.py`, survival rate among them.

It is a 5: it depends on what GitHub answers. It is not split, because the readers are only shaped by the measures that use them.

## Done when

- Every indicator the table marks computed or stand-in has a value or a reason, and a stand-in says it is one.
- An answer GitHub does not give yields no number, never zero.
- `asdlc measure list` run on this repository is in the pull request.
- `just check` passes.
