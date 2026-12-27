---
kind: spec
---
# Spec: Starting a task crashes on a file name that is not UTF-8

## Requirements

### R1: `asdlc task start`, with or without `--resume`, does not end in a traceback when git's message about a file it cannot create holds bytes that are not UTF-8

### R2: When git cannot create a file as `task start` moves the checkout or merges, the command prints what git said, naming the file

This holds with or without `--resume`. Each byte that is not UTF-8 is shown as the replacement character.

### R3: `task start` refuses when git cannot create a file as it moves the checkout, even when git exits 0

This holds with or without `--resume`, and for a symbolic link as for any other file.

### R4: A `task start` refused because git could not create a file as it moved the checkout leaves the checkout as it was

This holds with or without `--resume`. The checkout is on the branch or commit it was on, with nothing uncommitted. No local branch the command made remains, a local branch that was there before is at the commit it was at, and the command has put no branch or pull request on the remote and changed none there.

### R5: `task start` is not refused for what a switch that created every file leaves uncommitted

A submodule left at another commit, or a file that a `post-checkout` hook wrote, changed or removed, does not refuse the start.

### R6: When the merge of `--resume` cannot create a file, the command refuses and says what it left behind

This is the one refusal that does not leave everything as it was, and R4 does not cover it. What can be left is this, and no more:

- The pull request is a draft, so the task reads as claimed. One that was ready for review was made a draft, and one that was missing was opened. Neither is undone.
- Files that git wrote before it stopped can be left uncommitted: changed, removed, or new and untracked. The command removes none of them.
- The checkout goes back to where it was when git will switch there with those files in place. Otherwise it stays on the task's branch, and the command says that it could not put the checkout back.

The local task branch is at the commit it was at, no merge is in progress, and the remote's branch is unchanged. On stderr the command says that the pull request is left a draft, and names each path that git reports uncommitted once the checkout has been put back or left.

## Design

What happens now, tried on macOS with git 2.56.0 and a file `api/caf<byte E9>.py`:

- `git switch` prints `error: unable to create file`, with the name's bytes as they are, and exits **0**. The checkout is on the new branch, and `git status` shows the file as deleted. For a symbolic link the words are `unable to create symlink`, and the rest is the same.
- `_git` in `src/asdlc/io/git.py` decodes that message strictly and raises `UnicodeDecodeError`, so the exit status is never looked at.
- A start then has its checkout put back by `_put_back` in `src/asdlc/cli.py`, and nothing was left behind.
- `--resume` crashes the same way. With a local branch behind the remote's, that branch was left at the remote's commit. With no local branch, nothing was left behind.

So reading the message leniently is not enough by itself: tried that way, a start exits 0, pushes its claim, opens the draft and leaves the checkout with the file deleted. That start is refused (R3).

Tried with git alone, `git merge` given such a file or link exits non-zero (2 for a merge commit, 1 for a fast-forward), moves no branch and leaves no merge in progress, also when another file is in conflict. It does not leave the checkout clean: the other new files of the merge stay, untracked, and a fast-forward also leaves the files it changed as uncommitted changes. `git switch` back then carries them along, or refuses when the branch it is going to differs in one of them or tracks one of the new ones. After a switch that left the file out, both `git switch` back and `git reset --keep` to the earlier commit succeeded and left nothing uncommitted.

A directory whose name is not UTF-8 is different: `git switch` and `git merge` both say `fatal: cannot create directory at`, exit 128 and write nothing. Reading that message leniently is all it needs.

In `src/asdlc/io/git.py`, `switch`, `switch_new`, `switch_at`, `switch_from_remote` and `merge` give back a `Ran`: whether git exited 0, and what it wrote to stderr, decoded with replacement. `switch_back` and the callers of `switch` in `src/asdlc/cli.py` follow. `_git` stays strict for everything else. These calls run git with `LC_ALL=C`, because the words matched below are translated in other locales.

In `src/asdlc/cli.py`, `_carry_out` and `_carry_on` print that message, and a refusal because git would not switch or merge carries it too. The refusal for a merge that git would not make no longer gives an unset committer as its only cause. For R4, `task_start` notes the commit of a local task branch that was there before for a resume as well as for a start, so `_put_back` returns it there. Today it notes it for a start alone, so this also puts the branch back when a resume fails for another reason.

For R6, `_carry_on` keeps its order, the pull request and then the merge, and nothing is cleaned up. Removing what a failed merge wrote would take `git reset --hard` and `git clean` in a person's checkout, which can also remove what a hook or the person wrote meanwhile. Merging first would not spare that cleanup, and would add a failed pull request after a merge to undo. So when the merge fails, leaves no merge in progress and its message holds either of the two phrases below, `task_start` puts the checkout back as above, then prints what R6 names, read with `git.uncommitted`. A later `--resume` is refused while those files are uncommitted, as for any uncommitted change, so the person removes or restores them first.

For R3 and R5, a function in `src/asdlc/domain/build.py` takes what a switch wrote to stderr and refuses when it holds `unable to create file` or `unable to create symlink`. The same function tells R6's merge from one that git would not make for another reason. `_carry_out` and `_carry_on` ask it right after the switch, whatever git exited with, and before any commit, push or pull request. It matches git's own words and not what `git status` lists, because submodules and `post-checkout` hooks can leave entries there after a switch that created every file.

Someone on a file system that cannot write such a name cannot start a task in that repository while main holds it.

Git writes such a name without complaint on a file system that takes any bytes, so a test that relies on macOS refusing it does not fail there. The plan has to say how the tests make git fail to create a file where they run.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A refused start leaves the checkout as it was. | R4, except when the merge of `--resume` is what fails. R6 says what is left then: see C1. |

## Open questions from intent

## Areas of concern

### C1: A `--resume` whose merge fails does not meet the intent's constraint
- owner: Bruk Habtu

The constraint says a refused start leaves the checkout as it was. R6 leaves files behind, and can leave the checkout on the task's branch. It takes a resume of a local branch with its own work, and a remote's branch that brings in a name the file system cannot write. Meeting the constraint in full means removing files from a person's checkout, which this spec chooses not to do. Merging this spec accepts that exception.
