---
kind: spec
---
# Spec: A start that reuses a leftover local branch builds the task from an old main

## Requirements

### R1: After a start that exits 0, the task's branch holds every commit of the remote's `main` as the start fetched it

This holds with no local branch for the task and with a leftover one, including when the checkout is on the leftover branch as the start is run.

### R2: `task start` refuses and names a local task branch that holds a merge commit the remote's `main` lacks

Such a commit can hold work. The branch is left as it was.

### R3: When a start fails, a local task branch that was there before it is at the commit it was at before

This covers a start stopped with Ctrl-C, a push that claimed nothing and a pull request that could not be opened.

## Design

A leftover is stale when the remote's `main` has a commit the branch lacks. A branch that holds all of `main` is used as it is today, with the start commit it has.

- `read_start` in `src/asdlc/cli.py` also reads whether the local branch is stale, with `git.lacks(root, branch, git.REMOTE_MAIN)` from `src/asdlc/io/git.py`. `Found` in `src/asdlc/domain/build.py` gains a field for it.
- `start` in `src/asdlc/domain/build.py` refuses a local branch for which `Found.left_merge` is true (R2). `read_start` fills that field today and only `resume` reads it. It is needed because `git.commits` lists a range without merge commits, so `leftover` does not see them, and moving such a branch would drop them. This also refuses a branch whose merge commit holds no work of its own.
- `Start` gains a field that says the leftover is stale. For such a branch `_carry_out` in `src/asdlc/cli.py` puts it at the remote's `main`, with no upstream, and records a start commit on it (R1). Whether that commit keeps the old one's time is C1. It does not merge `main` into the leftover, which would leave a merge commit that R2 refuses if the start were killed before its push.
- Before it moves or adds to a branch that was there already, `task_start` notes the branch's commit. `_put_back` puts the branch back at that commit, whether the checkout started on that branch or on another (R3). Today `_put_back` keeps such a branch and does not undo a start commit added to it, and does nothing when the checkout started on the branch.
- `src/asdlc/io/git.py` gains what is needed to put a local branch at a commit.
- `resume` is not changed.

The decisions are tested in `tests/domain/test_build.py`, and the moving and putting back of a branch on real git in `tests/test_task_start.py`.

No requirement in force ends. building-a-task.R1 has the branch made from the remote's `main`, and building-a-task.R5 has a leftover that holds at most a start commit used again, which both still hold.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A local branch with work on it is still refused and named. | The refusal there is today stays, and R2 adds the branch whose work may be in a merge commit. |
| When a start fails, a local branch that was there before it is left as it was. | R3, and the design's note of the branch's commit. |

## Open questions from intent

### Q1: Does a leftover branch whose base is old keep its start commit, with the time it records, or get a new one?
- answer: carried

Carried to C1.

## Areas of concern

### C1: The time a task records as its start depends on a choice the intent leaves open
- owner: asdlc-loop

building-a-task.R2 has the empty start commit record when the task was started. A stale leftover can keep the time of the start commit it has, which may belong to a start that was given up, or record the time of this start. Keeping it does not mean keeping the same commit: R1 and the design need a commit on top of the remote's `main`, so keeping the time means making the start commit again with the old date. A leftover with no start commit gets a new one either way. The plan cannot settle how `_carry_out` records the commit until the owner answers.
