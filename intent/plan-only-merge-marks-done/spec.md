---
kind: spec
---
# Spec: Merging only a task's plan does not finish the task

## Requirements

### R1: A merge into `main` that brings only a task's own plan does not make the task done

The task's own plan is `intent/<slug>/tasks/<task>/plan.md`. This holds for a task of any size, and wherever a state is worked out from it: `task list`, `task show`, `intent list`, `intent show` and `requirement list`. A task that depends on it still waits.

### R2: After such a merge, a task with no open pull request and no commit that `main` lacks reads as `ready`

It holds whether its branch was deleted after the merge or kept, on the remote or in the clone. A task that depends on one that is not done reads as `waiting`, as any task does.

### R3: `asdlc task start` starts such a task again, whether or not its old branch was kept

The task's branch then holds everything on the remote's `main`, the merged plan included, and the new start commit. A new draft pull request is opened for it.

### R4: A start's push claims a task only when it makes the branch, or moves a kept branch from the commit it was read at

- replaces: building-a-task.R6

A kept branch is one that R2 reads past: on the remote, with no commit that `main` lacks, after a merge of the plan alone. When one task is started from two clones, at most one start succeeds, and the other changes nothing on the remote. A push the remote rejects, or answers as already up to date, claimed nothing. Such a start undoes what it made here, and names the pull request of the start that did claim the task when there is one.

### R5: A task reads as `done` once a merge of its branch brings any file but its own plan

That includes a merge after an earlier one that brought the plan alone, and a merge that brings the plan together with other files.

### R6: `task stop` leaves a draft for a plan not committed first only when the task of size 8 has no plan on `main`

- replaces: building-a-task.R19

For a task of size 8 with no `intent/<slug>/tasks/<task>/plan.md` on the remote's `main`, the first commit after the start has to add that file and change nothing else, or `task stop` leaves a draft. Merge commits are passed over, and the size is the one in the `task.md` on the remote's `main`. A commit at fault that is not on the remote yet is refused, as before. When the plan is on `main` already, the branch may start with code.

## Design

Nothing new is stored. Done is still worked out from the merges on `main`, now from the files each brought as well as its subject.

- `src/asdlc/io/git.py`: give each merge on `main`'s first-parent line as its subject and the files it brought (`merged_files` already reads the files), and give the branches whose every ref holds no commit that `main` lacks. `push_claim` takes the commit a kept branch was read at as its lease, in place of the empty one.
- `src/asdlc/domain/tasks.py`: `merged_branches` counts a merge for a `task/<slug>/<task>` branch unless the one file it brought is that task's own plan. The path is matched by its end, so a `--root` below the top of the repository still works. A branch with only plan merges and no commit that `main` lacks is not counted as existing, so its task reads as `ready`. A branch with no such merge is read as today.
- `src/asdlc/domain/build.py`: `Found` carries the merges with their files and, for a kept branch, its commit. A start accepts the push that moved that branch as its claim. A local branch left at the old tip is put at the remote's `main`, not switched to as it is. `start --resume` on a task that reads as `ready` this way is refused, and the reason says to run `asdlc task start`, without saying the branch is not on the remote. `faults` is told whether the task's plan is on `main`.
- `src/asdlc/cli.py`: read these facts and hand them to the two modules above.
- `plugins/asdlc/skills/building-a-task/SKILL.md` needs no change: it already writes a plan only when the task has none.

A start whose pull request cannot be opened deletes the branch, as today. For a kept branch that loses nothing, because all it held is on `main`.

A merge that holds only a plan stays possible. See C1.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A task whose work was merged still shows as done. | R5 |
| No state is written into a file. | Design: every state is worked out from the merges, branches and pull requests each time it is asked for |

## Open questions from intent

### Q1: Should merging a plan on its own be possible at all, or refused?
- answer: carried

Carried to C1. Neither the intent nor the code settles it.

## Areas of concern

### C1: Whether a plan-only merge should be refused is not decided
- owner: Bruk Habtu

This spec makes such a merge harmless and does not refuse it. The task's pull request is a draft, which `task stop` leaves for a person to read, so a merge takes a person marking it ready first. Refusing it would need something on GitHub that runs when a pull request is merged, which this spec does not design. The proposal is to leave it possible: the plan is then on `main`, and the task is built from there.

### C2: A merge that brings no file at all still marks the task done
- owner: Bruk Habtu

A task branch that holds only its empty start commit, marked ready by hand and merged, would still read as `done`. The intent speaks of a pull request that held the plan, so this spec leaves it as it is. The proposal is to treat it the same way, if the owner wants that in scope.

### C3: The measures still count a plan-only merge as a merged pull request
- owner: Bruk Habtu

`src/asdlc/domain/measures.py` counts every merged build branch. A task built after a plan-only merge has two merged pull requests, which can shift the Build values. The intent names `task list` and `task start` only, so the measures are not changed here.
