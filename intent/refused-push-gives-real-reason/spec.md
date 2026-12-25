---
kind: spec
---
# Spec: A push the remote refuses for its own rules is reported as another start having claimed the task

## Requirements

### R1: `task start` reports a refused push as refused by the remote when the remote's branch is as it was before the push

The task's branch on the remote is as it was before the push when there is still none, or when it is still at the commit the push was leased on. The reason says that the remote refused the push and that the task is not started. It names no other start and no pull request of one. What the remote printed is still shown on stderr, as it is today. The command still exits 1.

### R2: A start that lost to another start still says that another start claimed the task

This holds when the remote answered that the branch was up to date, and when it refused the push and, on being asked, shows the branch made or moved since before the push. The reason names the other start's pull request, or says that it has none yet, as it does today.

### R3: A start whose push the remote refused for its own rules leaves no start behind

The checkout is back where it was, the local branch the command made is gone, the remote's branch is as it was before the push and no pull request is opened.

### R4: When the remote cannot be asked about the branch after a refused push, `task start` says that it cannot tell why

The reason says that the remote refused the push, that the task is not started, and that it could not be checked whether another start claimed it. It does not say that one did.

## Design

The command decides from what the remote has after the refusal, not from the words of the refusal, which differ with the rule, the server and the version of git.

- `src/asdlc/io/git.py`: a new function asks the remote itself for the commit of one branch, with `git ls-remote`, without asking for credentials. It tells apart three answers: the branch's commit, no such branch, and the remote could not be asked. It does not read `refs/remotes/origin`, so what the last fetch brought does not affect the answer.
- `src/asdlc/domain/build.py`: `lost_claim` also takes that answer. After a push answered `!`, a branch made or moved since before the push means another start claimed the task, a branch as it was before the push means the remote refused the push for a reason of its own (R1), and no answer is R4. The push that `task start` makes today only makes a branch, so for it any branch found is one made since, and no branch is as it was before. A push answered `=` is read as today: the remote had the branch. A push with no answer for the branch is read as today.
- `src/asdlc/cli.py`: `_after_losing` asks for the branch and hands the answer to `lost_claim`. It still fetches and reads the pull requests as today.
- Tests: the reasons in `tests/domain/test_build.py`, the new read in `tests/io/test_git.py`, and in `tests/test_task_start.py` a start against a remote whose hook refuses a new branch. The tests there of a start that loses to another start stay.

Nothing changes in `untaken`, which words the refusals of `task stop`'s push.

The spec of `plan-only-merge-marks-done` is approved and not built. It lets a start claim a task by moving a kept branch from the commit it was read at. There the remote has the branch before the push, so whichever of the two is built second compares the answer with the commit the push was leased on: a branch still there is as it was before the push (R1), and a branch at any other commit was moved (R2).

If another start makes the branch and takes it off again, as `building-a-task.R7` does, between the refusal and the question, the refusal is reported as the remote's own. Running the command again then starts the task or gives the remote's refusal again.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A start whose push claims nothing still does not count as started. | R3, and R4 for when the cause cannot be told. Only a push that answers `*` for the branch goes on to the pull request, as today. |

## Open questions from intent

## Areas of concern

### C1: A start that did lose to another start may not be able to say so
- owner: the intent's author

The intent wants a start that lost to another start to still say so. When the remote refuses the push and then cannot be asked about the branch, the command does not know which of the two happened, so it cannot both say this and never blame another start wrongly. The proposal is R4: say that it cannot tell.

Decided 2026-12-25 by an agent in the owner's place: R4, say that it cannot tell. The command still exits 1 and the task is not started. Option not taken: report that another start claimed the task, which may be false.
