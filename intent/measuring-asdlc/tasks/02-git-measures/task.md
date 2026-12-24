---
kind: task
step: 2
delivers: [R1, R2, R5]
size: 5
---
# Task: Plan and Design measures, from git

## What to build

Step 2 of the plan: `src/asdlc/domain/measures.py` (new) with the spec's table of indicators and the functions for those computed from commits, the commit and merge readers in `src/asdlc/io/git.py`, `asdlc measure list` in `cli.py`, and its wording in `presentation`.

It is a 5: the indicator table, several functions and a new command. It is not split, because the command has nothing to show without the functions.

## Done when

- `asdlc measure list` prints one line for every indicator in the spec's table, each with stage, kind, and a value and count or why there is none.
- Nothing is written to disk by it.
- `just check` passes.
