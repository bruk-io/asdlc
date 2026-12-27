---
kind: spec
---
# Spec: A document command goes on when git left a file out

## Requirements

"The document commands" are `asdlc intent new`, `spec new`, `plan new`, with a slug or with `<slug>/<task>`, `task new` and `intent close`.

### R1: A document command refuses when git cannot create a file as it switches to the document's branch, even when git exits 0

This holds whether the branch is there already or the command makes it, and for a symbolic link as for any other file. The command exits 1.

### R2: Such a refusal prints what git said, naming the file, and does not end in a traceback

Each byte that is not UTF-8 is shown as the replacement character.

### R3: A document command refused for this leaves the checkout as it was

It is on the branch or commit it was on, and nothing is uncommitted that was not before. No document is written, no branch the command made remains, a local branch that was there before is at the commit it was at, and no commit has been made.

### R4: A document command is not refused for what a switch that created every file leaves uncommitted

A submodule left at another commit, or a file that a `post-checkout` hook wrote, changed or removed, does not refuse the command.

## Design

What the code does now, tried on macOS with git 2.56.0, a checkout behind a main that holds `api/caf<byte E9>.py`:

- With the document's branch there already, `intent new`, `spec new` and `intent close` exit 0, write their document and leave the file showing as deleted.
- With no branch yet, `intent new` and `intent close` still end in `UnicodeDecodeError`. `_on_branch` in `src/asdlc/cli.py` makes the branch with `git.create_branch`, which reads git's message strictly. `intent new` then has its checkout put back. `intent close` does not: it is left on the new branch with the file deleted.

From the code alone, not tried: with no branch yet and a file whose name is UTF-8 that git cannot create, `create_branch` sees exit 0 and the command goes on, because it does not read the message. `plan new` and `task new` were not tried. They move the checkout through the same `_on_branch`.

`_on_branch` gets both of its moves from `src/asdlc/io/git.py` as a `Ran`, run as `_switching` runs them: the message decoded with replacement, `LC_ALL=C` and `checkout.workers=1`. The branch it makes keeps the upstream that `create_branch` gives it today. What `asdlc branch new` does is not changed.

In `src/asdlc/cli.py`, `_on_branch` asks `build.uncreated`, which is in `src/asdlc/domain/build.py` and which `task start` uses, right after either move and whatever git exited with. When it is true, `_on_branch` prints git's message and raises, before any start commit or document. `intent new`, `spec new`, `plan new` and `task new` already call it inside `_putting_back`, which switches back and deletes a branch this run made. `intent close` calls it outside, so it is brought inside `_putting_back` too.

`intent close` is included because it makes `closed.md`, which is a document. The check is on git's message and not on what `git status` lists, because submodules and hooks can leave entries there after a switch that created every file (R4).

The tests are in `tests/test_cli.py` and `tests/io/test_git.py`, on a real repository. A file system that takes any bytes writes such a name without complaint, so the plan has to say how the tests make git fail to create a file where they run.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A switch that leaves nothing out refuses nothing. | R4, except where a `post-checkout` hook prints git's own words. Not met in that case: see C1. |

## Open questions from intent

## Areas of concern

### C1: A hook that prints git's words refuses a switch that left nothing out
- owner: Bruk Habtu

The refusal rests on git's message holding `unable to create file` or `unable to create symlink`, and a `post-checkout` hook writes to the same stream. A hook that prints either phrase would refuse a switch that created every file, against the constraint. The plan for `task-start-crashes-on-non-utf8-names` names the same risk for `task start`. The proposal is to accept it: reading `git status` instead would refuse for submodules and hooks in more ordinary cases. Merging this spec accepts that exception.

### C2: A file left out before the document command runs is not noticed
- owner: Bruk Habtu

`asdlc branch new` moves the checkout and makes no document, so this spec leaves it as it is. A document command run when its branch is already checked out moves nothing, so it refuses nothing. After a `branch new tasks/<slug>` that left a file out, `task new` would go on with the file still showing as deleted. The proposal is to keep to the intent's commands that make a document and to take `branch new` as separate work if it is wanted.
