---
kind: plan
---
# Plan: A document command goes on when git left a file out

## Files that change

- src/asdlc/cli.py
- src/asdlc/io/git.py
- tests/test_cli.py
- tests/io/test_git.py

## Order of work

### Step 1: Refuse a document command whose switch left a file out

- delivers: R1, R2, R3, R4

`_on_branch` judges its switch, to a branch that exists or to a new one, with
the check `asdlc task start` already uses. `create_branch` gives back what git
said, so that the check can read it. `intent close` puts the checkout back as
the other commands that make a document do.

## Risks

A refusal where there was none before. It needs git's own message that it could
not create a file, so a switch that leaves nothing out refuses nothing.

`asdlc branch new` makes no document and is left as it is: it makes its branch
with `create_branch_strictly`, which reads git's message as it always has.

## Proof

A test in `tests/test_cli.py` runs each command that makes a document, with the
branch there and without it, against a name git cannot create. Each refuses, and
the branches, the checkout and the files are as they were. The tests of commands
that succeed still pass.
