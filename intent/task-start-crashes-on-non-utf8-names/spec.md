---
kind: spec
---
# Spec: Starting a task crashes on a file name that is not UTF-8

## Requirements

### R1: `asdlc task start`, with or without `--resume`, does not end in a traceback when git's message about a file it cannot create holds bytes that are not UTF-8

### R2: When git cannot create a file as `task start` moves the checkout or merges, the command prints what git said, naming the file

This holds with or without `--resume`. Each byte that is not UTF-8 is shown as the replacement character.

### R3: `task start` refuses when git cannot create a file, even when git exits 0

This holds with or without `--resume`, and for a symbolic link as for any other file.

### R4: A `task start` that is refused after git could not create a file leaves the checkout as it was

This holds with or without `--resume`. The checkout is on the branch or commit it was on, with nothing uncommitted. No local branch the command made remains, a local branch that was there before is at the commit it was at, and the command has put no branch or pull request on the remote and changed none there.

### R5: `task start` is not refused for what a switch that created every file leaves uncommitted

A submodule left at another commit, or a file that a `post-checkout` hook wrote, changed or removed, does not refuse the start.

## Design

What happens now, tried on macOS with git 2.56.0 and a file `api/caf<byte E9>.py`:

- `git switch` prints `error: unable to create file`, with the name's bytes as they are, and exits **0**. The checkout is on the new branch, and `git status` shows the file as deleted. For a symbolic link the words are `unable to create symlink`, and the rest is the same.
- `_git` in `src/asdlc/io/git.py` decodes that message strictly and raises `UnicodeDecodeError`, so the exit status is never looked at.
- A start then has its checkout put back by `_put_back` in `src/asdlc/cli.py`, and nothing was left behind.
- `--resume` crashes the same way. With a local branch behind the remote's, that branch was left at the remote's commit. With no local branch, nothing was left behind.

So reading the message leniently is not enough by itself: tried that way, a start exits 0, pushes its claim, opens the draft and leaves the checkout with the file deleted. That start is refused (R3).

Tried with git alone, `git merge` given such a file exits non-zero (2 for a merge commit, 1 for a fast-forward), moves nothing and leaves no merge in progress. After a switch that left the file out, both `git switch` back and `git reset --keep` to the earlier commit succeeded and left nothing uncommitted.

In `src/asdlc/io/git.py`, `switch`, `switch_new`, `switch_at`, `switch_from_remote` and `merge` give back a `Ran`: whether git exited 0, and what it wrote to stderr, decoded with replacement. `switch_back` and the callers of `switch` in `src/asdlc/cli.py` follow. `_git` stays strict for everything else.

In `src/asdlc/cli.py`, `_carry_out` and `_carry_on` print that message, and a refusal because git would not switch or merge carries it too. The refusal for a merge that git would not make no longer gives an unset committer as its only cause. For R4, `task_start` notes the commit of a local task branch that was there before for a resume as well as for a start, so `_put_back` returns it there. Today it notes it for a start alone, so this also puts the branch back when a resume fails for another reason.

For R3 and R5, a function in `src/asdlc/domain/build.py` takes what a switch wrote to stderr and refuses when it holds `unable to create file` or `unable to create symlink`. `_carry_out` and `_carry_on` ask it right after the switch, whatever git exited with, and before any commit, push or pull request. It matches git's own words and not what `git status` lists, because submodules and `post-checkout` hooks can leave entries there after a switch that created every file.

Someone on a file system that cannot write such a name cannot start a task in that repository while main holds it.

Git writes such a name without complaint on a file system that takes any bytes, so a test that relies on macOS refusing it does not fail there. The plan has to say how the tests make git fail to create a file where they run.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A refused start leaves the checkout as it was. | R4 |

## Open questions from intent

## Areas of concern
