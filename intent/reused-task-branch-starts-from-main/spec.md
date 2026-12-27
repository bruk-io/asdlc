---
kind: spec
---
# Spec: A start that reuses a leftover local branch builds the task from an old main

## Requirements

### R1: After `task start` without `--resume` exits 0, the task's branch holds every commit of the remote's `main` as it fetched it

This holds with no local branch for the task and with a leftover one, including when the checkout is on the leftover branch as the command is run.

### R2: `task start` without `--resume` refuses and names a local task branch that holds a merge commit the remote's `main` lacks

Such a commit can hold work. The branch is left as it was.

### R3: When `task start` without `--resume` fails, a local task branch that was there before it is at the commit it was at before

This covers a start stopped with Ctrl-C, a push that claimed nothing and a pull request that could not be opened.

## Design

This design is for `task start` without `--resume`. A leftover is stale when the remote's `main` has a commit the branch lacks. A branch that holds all of `main` is used as it is today, with the start commit it has, unless R2 refuses it.

- `read_start` in `src/asdlc/cli.py` also reads whether the local branch is stale, with `git.lacks(root, branch, git.REMOTE_MAIN)` from `src/asdlc/io/git.py`. `Found` in `src/asdlc/domain/build.py` gains a field for it.
- `start` in `src/asdlc/domain/build.py` refuses a local branch for which `Found.left_merge` is true (R2). `read_start` fills that field today and only `resume` reads it. It is needed because `git.commits` lists a range without merge commits, so `leftover` does not see them, and moving such a branch would drop them. This also refuses a branch whose merge commit holds no work of its own.
- `Start` gains a field that says the leftover is stale. For such a branch `_carry_out` in `src/asdlc/cli.py` puts it at the remote's `main`, with no upstream, and records a new start commit on it, with the time of this start, as it does for a branch it makes (R1, and see C1). It does not merge `main` into the leftover, which would leave a merge commit that R2 refuses if the start were killed before its push.
- Before a start moves or adds to a branch that was there already, `task_start` notes the branch's commit. `_put_back` puts the branch back at that commit, whether the checkout started on that branch or on another (R3). Today `_put_back` keeps such a branch and does not undo a start commit added to it, and does nothing when the checkout started on the branch.
- `src/asdlc/io/git.py` gains what is needed to put a local branch at a commit.
- `resume` is not changed, and a `--resume` that fails is put back as it is today.

plan-only-merge-marks-done is accepted, not yet built, and changes the same code. It has `start` put a local branch left at the old tip of a kept branch at the remote's `main`, with a new start commit. Such a local branch is stale as defined here, so one field of `Start` and one move in `_carry_out` serve both, and whichever is built second uses what the first added.

- A kept branch gets a new start commit under plan-only-merge-marks-done.R3. C1 does not apply to it.
- R2 does not refuse a local branch left at the old tip, which holds no commit that `main` lacks.
- When such a start fails, R3 puts the local branch back at the old tip. This holds too for a start whose pull request could not be opened and whose branch was deleted from the remote.
- The lease `push_claim` takes for a kept branch, and what `Found` carries for it, are that spec's and are not changed here.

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

Carried to C1, which proposes a new one.

## Areas of concern

### C1: A stale leftover's start commit gets the time of this start, not the old one
- owner: asdlc-loop

The intent leaves this open. The proposal, which the design follows, is a new time: building-a-task.R2 has the empty start commit record when the task was started, and the old commit may belong to a start that was given up. It also needs nothing more than the commit a start makes today. Merging this spec accepts it.

To override it, keep the old time: `_carry_out` then makes the start commit again on top of the remote's `main` with the old commit's date, which `src/asdlc/io/git.py` would have to read and set. A leftover with no start commit gets a new time either way.

This covers only a stale leftover. One that holds all of `main` keeps the start commit it has, as today, and a task started again after a plan-only merge gets a new one.

Decided 2026-12-25 by an agent in the owner's place: a stale leftover gets a new start commit, with the time of this start. Not taken: keeping the old commit's time.
