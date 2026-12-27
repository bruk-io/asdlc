---
kind: spec
---
# Spec: With showUntrackedFiles=no, task stop marks a pull request ready while a needed file is unpushed

## Requirements

### R1: With `status.showUntrackedFiles=no`, `asdlc task stop` refuses a checkout that has an untracked file git does not ignore

It refuses as it does any uncommitted change: exit 1, the reason names what is uncommitted, and nothing is run, pushed or posted.

### R2: With that setting, a check that leaves an untracked file git does not ignore counts as failed

The pull request is left a draft, the comment names what the check left, and `task stop` exits 1.

### R3: With that setting, `asdlc task start` refuses a checkout that has an untracked file git does not ignore

It refuses as it does any uncommitted change, with `--resume` and without it, and makes nothing.

### R4: With that setting, a file git ignores does not count as uncommitted

A checkout whose only untracked files are ignored ones is not refused, and a check that leaves only ignored files has not failed for that.

## Design

All three of the outcomes read the checkout through one function, `uncommitted` in `src/asdlc/io/git.py`. It runs `git status --porcelain -z`, which follows the user's `status.showUntrackedFiles`. `read_start` in `src/asdlc/cli.py` calls it for what `task start` and `task stop` decide on, and `task_stop` calls it again after the checks.

The function passes `--untracked-files=normal` to that command. The flag is git's default mode, given for the one command, so it wins over the setting and writes nothing to any configuration. Nothing in `domain` or `cli.py` changes: `src/asdlc/domain/build.py` already turns a non-empty list into the refusal.

`normal` names a folder that holds only untracked files as the folder, not as each file in it. That is what a user with git's default sees now. A user who has set `all` will see the folder too, where they now see each file. `all` was not chosen, because it would change the reason and the comment for everyone on the default.

A test in `tests/io/test_git.py` sets `status.showUntrackedFiles` to `no` in its own repository and checks that `uncommitted` lists an untracked file and leaves out an ignored one. It is a real-git test because the behaviour is git's own.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A file git ignores does not count as uncommitted. | R4: `--untracked-files=normal` lists no ignored file. |
| asdlc does not change the user's git configuration. | The design: the mode is a flag on the one `git status` command, and no configuration is written. |

## Open questions from intent

## Areas of concern
