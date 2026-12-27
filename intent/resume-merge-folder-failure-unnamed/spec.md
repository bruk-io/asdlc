---
kind: spec
---
# Spec: A resume that cannot create a folder names no files left behind

## Requirements

### R1: When the merge of `task start --resume` fails and leaves no merge in progress, the command names every path git reports uncommitted afterwards

- replaces: task-start-crashes-on-non-utf8-names.R6

This holds whatever stopped the merge, and the command refuses. This refusal need not leave everything as it was, and `task-start-crashes-on-non-utf8-names.R4` does not cover it. What can be left is this, and no more:

- The pull request is a draft, so the task reads as claimed. One that was ready for review was made a draft, and one that was missing was opened. Neither is undone.
- What git changed in the checkout before it stopped can be left uncommitted: files changed, removed, or new and untracked.
- The checkout goes back to where it was when git will switch there with those changes in place. Otherwise it stays on the task's branch, and the command says that it could not put the checkout back.

The local task branch is at the commit it was at, no merge is in progress, and the remote's branch is unchanged. On stderr the command says that the pull request is left a draft, and names each path that git reports uncommitted once the checkout has been put back or left. When nothing is left uncommitted it says so.

### R2: When the merge of `--resume` cannot create a folder, the reason says that git could not create a folder

This holds for an ordinary folder and for a submodule's folder, and for a name that is UTF-8 as for one that is not. What git printed, naming the folder, is shown above the reason.

### R3: A refused merge of `--resume` tells the person to set user.name and user.email only when git said it does not know who is committing

### R4: When the merge of `--resume` is refused, the command neither removes nor restores what git left in the checkout

It runs no cleanup. The paths git left uncommitted, deletions included, are named under R1.

## Design

Tried with git 2.56.0 on macOS and git alone, on a branch that adds `a.txt`, a folder or submodule named `caf<byte E9>`, and `z.txt`, and changes `m.txt`:

| Git is asked to | Folder | Submodule |
|---|---|---|
| merge, fast-forward | `fatal: cannot create directory at`, exit 128, `a.txt` left untracked | `error: cannot create submodule directory`, exit 1, `a.txt` and `z.txt` left untracked and `m.txt` changed |
| merge, with a merge commit | the same | the same words, exit 2, `a.txt` and `z.txt` left untracked |
| switch | the same as a merge, and the branch does not move | the same words, exit **0**, the branch moves and the folder reads as deleted |

No merge was left in progress in any case.

A failed merge can also leave a file deleted. With git 2.56.0, on a branch that also deletes `old.txt`, a fast-forward and a merge with a merge commit that stopped at an ordinary folder, and a fast-forward that stopped at a submodule's folder, each left no merge in progress and left ` D old.txt`.

So the spec for `task-start-crashes-on-non-utf8-names` is wrong that git writes nothing for a folder.

In `src/asdlc/cli.py`, `_carry_on` today raises for a merge that git would not make unless `build.uncreated` matches what git said, and `task_start` then puts the checkout back and names nothing. Instead, every merge that fails and leaves no merge in progress goes the way a file that could not be created goes now: `task_start` puts the checkout back with `_put_back`, reads `git.uncommitted`, and refuses with a reason that lists what is left (R1). Nothing is cleaned up or restored (R4), so a file git deleted before it stopped stays deleted and is named.

In `src/asdlc/domain/build.py`, the function that words that refusal (`uncreated_merge` today) takes what git said and chooses the reason:

- it holds `unable to create file` or `unable to create symlink`: git could not create a file, as now;
- it holds `cannot create directory at` or `cannot create submodule directory`: git could not create a folder (R2);
- it holds `Committer identity unknown`: git does not know who is committing, so set user.name and user.email (R3). Git 2.56.0 prints this both with no address and with an empty name, under `LC_ALL=C`, which `git.merge` sets;
- anything else: git would not make the merge, and what stopped it is what git said.

Each is followed by the draft pull request and the paths, as the file's reason is now. `uncreated` itself stays as it is, so what `_switched` refuses does not change.

`tests/conftest.py`'s `unwritable` fixture makes git fail to create a folder on any file system, given a name such as `api/<folder>/<file>`, or mode `160000` for a submodule. The test of an unset committer in `tests/test_task_start.py` expects today's wording and changes with it. The help of `task start` in `src/asdlc/cli.py` says what a failed merge leaves, for any cause.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The command removes no file from the checkout. | R4. The design adds no cleanup: what a failed merge left is named and left as it is. A file that git itself deleted before it stopped is named under R1. |

## Open questions from intent

## Areas of concern

### C1: A switch that cannot create a folder also leaves files unnamed
- owner: Bruk Habtu

`git switch` stopped at an ordinary folder leaves the files it had already written, as the merge does. `task start`, with or without `--resume`, then says only that git would not switch. The intent's title covers a resume that cannot create a folder, and its outcome speaks of a resume whose merge fails, so this spec keeps to the merge. It was tried with git alone, not through the command. Proposed: capture it as its own intent, or revise this one before merging the spec.

### C2: A switch that cannot create a submodule's folder is not refused
- owner: Bruk Habtu

`git switch` exits 0 and prints `cannot create submodule directory`, which `build.uncreated` does not match. From reading `_switched`, `task start` then carries on and claims the task with the folder missing. It was tried with git alone, not through the command. It is outside this intent's outcome. Proposed: capture it as its own intent.
