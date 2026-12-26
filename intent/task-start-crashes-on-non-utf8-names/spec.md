---
kind: spec
---
# Spec: Starting a task crashes on a file name that is not UTF-8

## Requirements

### R1: `asdlc task start`, with or without `--resume`, does not end in a traceback when git's message about a file it cannot create holds bytes that are not UTF-8

### R2: When git cannot create a file as `task start` moves the checkout, the command prints what git said, naming the file

This holds with or without `--resume`, and whether the command then refuses or goes on (C1). Each byte that is not UTF-8 is shown as the replacement character.

### R3: A `task start` that is refused after git could not create a file leaves the checkout as it was

This holds with or without `--resume`. The checkout is on the branch or commit it was on, with nothing uncommitted. No local branch the command made remains, a local branch that was there before is at the commit it was at, and the command has put no branch or pull request on the remote. Whether such a start has to be refused is not settled here (C1).

## Design

What happens now, tried on macOS with git 2.56.0 and a file `api/caf<byte E9>.py`:

- `git switch` prints `error: unable to create file`, with the name's bytes as they are, and exits **0**. The checkout is on the new branch, and `git status` shows the file as deleted.
- `_git` in `src/asdlc/io/git.py` decodes that message strictly and raises `UnicodeDecodeError`, so the exit status is never looked at.
- A start then has its checkout put back by `_put_back` in `src/asdlc/cli.py`, and nothing was left behind.
- `--resume` crashes the same way. With a local branch behind the remote's, that branch was left at the remote's commit. With no local branch, nothing was left behind.

So reading the message leniently is not enough by itself: tried that way, a start exits 0, pushes its claim, opens the draft and leaves the checkout with the file deleted. What it should do then is C1.

In `src/asdlc/io/git.py`, `switch`, `switch_new`, `switch_at` and `switch_from_remote` give back a `Ran`: whether git exited 0, and what it wrote to stderr, decoded with replacement. `switch_back` and the callers of `switch` in `src/asdlc/cli.py` follow. `_git` stays strict for everything else.

In `src/asdlc/cli.py`, `_carry_out` and `_carry_on` print that message, and a refusal because git would not switch carries it too. For R3, `task_start` notes the commit of a local task branch that was there before for a resume as well as for a start, so `_put_back` returns it there. Today it notes it for a start alone, so this also puts the branch back when a resume fails for another reason.

If C1 is decided as proposed, `cli.py` reads `git.uncommitted` right after the switch. The checkout was clean before it, so anything listed is something git did not write. The wording of that refusal is a function in `src/asdlc/domain/build.py`. This does not rest on the text of git's message.

Git writes such a name without complaint on a file system that takes any bytes, so a test that relies on macOS refusing it does not fail there. The plan has to say how the tests make git fail to create a file where they run.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A refused start leaves the checkout as it was. | R3 |

## Open questions from intent

## Areas of concern

### C1: git says it could not create the file and still exits 0, so a start that no longer crashes can go ahead with the file missing
- owner: Bruk Habtu

The intent asks that `task start` say what git could not do and not crash, and speaks of a refused start. It does not say whether this case is a refusal. Two ways meet the requirements:

- **Refuse.** The start fails, names the file and puts the checkout back. Nobody on such a file system can start a task in that repository while main holds the name.
- **Go on with a warning.** The task is claimed and the checkout lacks a tracked file. `task stop` refuses a checkout with uncommitted changes, and a `git commit -a` on the branch would commit the deletion.

Proposed: refuse. Merging this spec as written does not choose between them, so say which, here or on the pull request.

The same question stands for `--resume` when git cannot create a file while merging the remote's branch into a local one. That path does not decode git's output, so it does not crash, and what git exits with there was not tried.
