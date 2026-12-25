---
kind: spec
---
# Spec: Copying a repository for a replayed task survives git's own maintenance

## Requirements

### R1: No git command that `asdlc eval start` runs to make a copy starts git's automatic maintenance in that copy

This holds whatever the person's global git settings say about `maintenance.auto` and `gc.auto`.

### R2: A copy is made when a lock file in the `.git` folder being copied vanishes while it is being copied

This is about the file-by-file copies `asdlc eval start` makes, of a whole copy and of its `.git` alone. A file ending in `.lock` outside `.git`, such as `uv.lock`, is still copied.

### R3: When any other file in the `.git` folder being copied cannot be copied, `asdlc eval start` ends with an error and starts no run in that copy

## Design

**What is copied.** `_replay` in `src/asdlc/cli.py` makes one clean copy with `make_copy` in `src/asdlc/io/evals.py`, which fetches the starting commit from the person's repository with git and commits in the copy. `copy_folder` then copies the clean copy twice, and `restore_git` copies its `.git` once more, both with `shutil.copytree`. So the folders copied file by file are `asdlc`'s own. The person's repository is read through `git fetch`.

**How maintenance can be running there.** Git runs `maintenance run --auto`, detached, after some commands, as the docstring of `_no_background_git` in `tests/conftest.py` says of a commit. That fixture turns it off for the tests through `GIT_CONFIG_COUNT`. `_environment` in `src/asdlc/io/evals.py` drops every variable that `git rev-parse --local-env-vars` names, and `GIT_CONFIG_COUNT` is one of them on git 2.56.0. So the setting does not reach the git commands that make a copy. This is from reading the code. The failure was not reproduced, and which copy it happened in was not reported.

**No maintenance in a copy (R1).** `make_copy` sets `maintenance.auto` to `false` and `gc.auto` to `0` in the copy's own configuration, straight after `git init` and before the fetch. The configuration is in `.git`, so the other copies have it too. A git command the run or a check makes in such a copy then starts no automatic maintenance either.

**Lock files (R2, R3).** `copy_folder` and `restore_git` leave out files ending in `.lock` that are inside `.git`. Git does not keep history in such a file, and a ref name cannot end in `.lock`. Nothing else is left out, and no error from `shutil.copytree` is caught, so any other file that goes missing still ends the command.

The files that change are `src/asdlc/io/evals.py` and `tests/io/test_eval_runs.py`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A file that belongs to the repository's history is never left out of the copy without an error. | R3, and only lock files inside `.git` are left out |

## Open questions from intent

### Q1: Is this what makes the other `eval start` tests fail under load?
- answer: carried

Neither the intent nor the code says. The reason those runs gave is not recorded in the intent `eval-start-tests-hold-under-load`. Carried to C1.

## Areas of concern

### C1: This may not be why the other `eval start` tests fail under load
- owner: Bruk Habtu

The vanished lock was reported once and not reproduced. Building this spec does not show that the failures described in `eval-start-tests-hold-under-load` are gone. The proposal is to leave that intent as it is and to judge its failures by the output its own R1 asks for.

**Decided 2026-12-25 by an agent in the owner's place:** build this spec as it is, claim no fix for the other failures, and leave the intent `eval-start-tests-hold-under-load` unchanged. Option not taken: hold this spec until the lock is reproduced and shown to be what makes those tests fail, which may never happen.

### C2: Maintenance started by something else can still stop a copy
- owner: Bruk Habtu

The intent's outcome is that a replayed task starts while maintenance is running in the repository being copied. R1 stops `asdlc`'s own git commands from starting it, and R2 covers the lock file. Maintenance that something else runs in a copy could also move objects into a pack while they are being copied. The copy would then fail with an error, as R3 asks, and the task would not start, so the outcome is not met for that case. The proposal is to accept this, because the copies are new folders that only `asdlc` and what it runs there know of. The other course is to require a copy that is retried or made by git.

**Decided 2026-12-25 by an agent in the owner's place:** accept that maintenance started by something other than `asdlc` can still stop a copy. The copy then ends with an error, as R3 asks, and no run starts in it, so no file is left out without one. The intent's outcome is not met for that case. Option not taken: require a copy that is retried or made by git, which adds machinery for a case nobody has reported.
