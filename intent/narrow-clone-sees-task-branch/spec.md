---
kind: spec
---
# Spec: In a single-branch or shallow clone, a just-started task reads as not on the remote

## Requirements

### R1: In a single-branch clone, `asdlc task stop` stops a task that was started in that clone

A single-branch clone here is one made with `git clone --single-branch`, or by `git clone --depth` left to its default. The command does not say the task's branch is not on the remote, and it goes on to the outcome it would reach in a clone that fetches every branch.

### R2: In a single-branch clone, `asdlc task start --resume` resumes a task that was started in that clone

The checkout ends on the task's branch with its pull request a draft, as building-a-task.R8 says.

### R3: In a `--depth 1` clone, `asdlc task stop` stops a task that was started in that clone

### R4: In a `--depth 1` clone, `asdlc task start --resume` resumes a task that was started in that clone

### R5: A clone that fetches every branch learns of every branch it learns of today

This includes a shallow clone that fetches every branch. After the fetch of a `task` command, each branch of the remote is known in the clone, and one deleted on the remote no longer is.

### R6: `task stop` and `task start --resume` still refuse a task whose branch is not on the remote

This holds in every clone, including a narrow one that knew of the branch before it was deleted on the remote.

### R7: In a single-branch or `--depth 1` clone, a task's branch that was deleted on the remote does not go on making its task read as claimed

Once a `task` command has fetched, `asdlc task list` and `asdlc task show` give the state they would give had asdlc never brought the branch in.

## Design

The `task` commands fetch with `git fetch --prune origin` (`fetch` in `src/asdlc/io/git.py`), which follows the clone's own fetch settings. `read_start` in `src/asdlc/cli.py` then fills `Found.branches` from `git.remote_branches`, which lists `refs/remotes/origin/`. `stop` and `resume` in `src/asdlc/domain/build.py` refuse a task whose branch is not in that list. An audit found that in a single-branch clone and in a `--depth 1` clone, no ref for the task's branch appears there after `task start`.

The design brings one more branch into a narrow clone than it was set up to fetch, which is the intent's Q1, decided under C1.

- `src/asdlc/io/git.py` gains a function that asks the remote about one branch, by name, and brings it into `refs/remotes/origin/<branch>`. When the remote says it has no such branch, the function leaves no ref of that name there.
- `task start`, `task start --resume` and `task stop` in `src/asdlc/cli.py` call it for the task they were given, after their fetch and before `read_start`. It is held to the limits of building-a-task.R10: it never asks for credentials, it gives up after 20 seconds in all with the fetch, and when it fails the command says so and exits 1.
- `read_start`, the decisions in `src/asdlc/domain/build.py`, and what reads `origin/<branch>` afterwards then find the ref as they do in a full clone.
- The fetch by the clone's own settings is not changed, and those settings are not written to.
- A ref brought in this way stays behind when its branch is later deleted on the remote, and `task list` would read it as a claim. So after each successful fetch of a `task` command, when the clone holds a ref under `refs/remotes/origin/task/` that its fetch settings do not cover, the remote is asked which of those branches it still has, and the ref of each one it does not have is removed. When the remote gives no answer, nothing is removed. The same limits as above apply.

Removing the ref matters for R6. A pruning fetch is not expected to remove a ref that the clone's fetch settings do not cover, so one left from an earlier call could show a deleted branch as still there. This, and whether a `--depth 1` clone has the history that the merges in `task stop` and `task start --resume` need, have not been tried for this spec. The tests settle both on real repositories.

The proof:

- a test in `tests/io` of the new function on a narrow clone, for a branch that is there and for one that has been deleted;
- tests in `tests/test_task_start.py` that start, stop and resume a task in a single-branch clone and in a `--depth 1` clone over `file://`, and that are refused after the branch is deleted on the remote;
- a test that `task list` in a single-branch clone does not show a task as claimed once its branch is deleted on the remote;
- a test that a clone fetching every branch still has every branch.

The intents `resume-keeps-local-merge-work` and `refused-push-gives-real-reason` have specs that change the same start and resume code. Neither changes what these requirements ask.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| In a clone that fetches every branch today, asdlc still learns of every branch it learns of today. | R5. The general fetch is not changed, and asking about one branch only adds or removes that branch's ref, as the remote has it |
| A task whose branch really is not on the remote is still refused. | R6, and the removal of a ref the remote no longer has |

## Open questions from intent

### Q1: May asdlc bring into a narrow clone more branches than that clone was set up to fetch?
- answer: carried

Carried to C1, where it is decided: yes, the branch of the task named in the command. The intent does not say, and the code does not settle it.

## Areas of concern

### C1: The design brings into a narrow clone a branch it was not set up to fetch, and nobody has said it may
- owner: asdlc-loop

Someone who makes a single-branch or shallow clone has chosen to hold less. The proposal is to allow it for one branch only, that of the task named in the command, without changing the clone's fetch settings. It leaves that branch's commits, and a ref for it, in the clone.

If the answer is no, the design has to change: the commands would ask the remote about the branch without keeping a ref for it, and `task stop` and `task start --resume` would still need the branch's commits whenever the remote has ones the clone lacks. R1 to R4 might then not all hold, and this spec would have to say which.

**Decided 2026-12-25 by an agent in the owner's place:** asdlc may bring in the one branch of the task named in the command, without changing the clone's fetch settings.

Reason: the person named that task and asks to start, resume or stop it, which needs its commits.

Not taken: keeping no ref and only asking the remote about the branch, under which R1 to R4 might not all hold.
