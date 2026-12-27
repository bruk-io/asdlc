---
kind: spec
---
# Spec: A git status that fails is not read as a clean checkout

## Requirements

### R1: `asdlc task start` refuses when git cannot say what is uncommitted

It refuses with `--resume` and without it, exits 1, and makes, switches and pushes no branch and opens no pull request.

### R2: `asdlc task stop` refuses when git cannot say what is uncommitted before the checks

It exits 1, runs no check, merges nothing, pushes nothing, and posts and marks nothing on the pull request.

### R3: `asdlc task stop` refuses when git cannot say what is uncommitted after the checks

It exits 1, pushes nothing, and posts and marks nothing on the pull request. The checks have run by then, and what was merged into the local branch before them stays there.

### R4: That refusal says git could not tell what is uncommitted, and why

It holds what git printed about the failure. It does not say the checkout has uncommitted changes, and it does not name an empty list of them.

### R5: A clean checkout still starts and stops as now

## Design

`uncommitted` in `src/asdlc/io/git.py` runs `git status` through `_git`, which gives None for a command that fails and drops what it printed. `uncommitted` turns that None into an empty string, and so into the empty answer that means a clean checkout.

The function keeps the two answers apart. It runs the command itself so that it has stderr, and hands back either the paths or, when git exits non-zero, what git said, as plain values. It decides nothing. The command and its `--untracked-files=normal` flag stay as they are, and `_git` does not change for its other callers.

It has two callers, both in `src/asdlc/cli.py`:

- `read_start` reads for `task start`, `task start --resume` and `task stop`. `Found` in `src/asdlc/domain/build.py` carries what git said beside the paths. `_dirty` in that file turns it into the refusal, so it comes in the place an uncommitted change does now: in `start`, `resume` and `stop`, the reasons given ahead of that one are still given first, a merge in progress among them. This meets R1, R2 and R4.
- `task_stop` calls `uncommitted` again after the checks, to find what they left. A failure there is refused before the push, as a commit that moved under the checks is now. The wording is the same as for the first read. This meets R3 and R4. The pull request is left as it was, and is not made a draft, because the command refuses and does not reach an outcome.

The refusals are unit tests on plain data in `tests/domain`. A test in `tests/io/test_git.py` sets `status.showUntrackedFiles=bogus` in its own repository and checks that `uncommitted` reports the failure, because the behaviour is git's own. R3 is a whole-command test: a check breaks `git status` and the test reads what was pushed and posted.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A clean checkout still starts and stops as now. | R5: a `git status` that succeeds gives the same paths as now, and nothing else about either command changes. |

## Open questions from intent

## Areas of concern
