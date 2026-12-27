---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 2
---

# Task: Ask git for untracked files whatever the user's setting is

## What to build

Step 1 of the plan, the whole of it. `uncommitted` in `src/asdlc/io/git.py` runs `git status --porcelain -z`, which follows the user's `status.showUntrackedFiles`. With the setting at `no`, `asdlc task stop` does not see an untracked file and can mark a pull request ready while a file the checks need was never pushed.

- In `src/asdlc/io/git.py`, add `--untracked-files=normal` to that command, and say in the docstring of `uncommitted` that the user's `status.showUntrackedFiles` does not change the answer. The parsing of the entries stays as it is, and nothing is written to any git configuration.
- In `tests/io/test_git.py`, add a test beside `test_what_is_uncommitted_is_changed_staged_and_untracked_and_not_ignored`. On the `remote` fixture, set `status.showUntrackedFiles` to `no` with `run_git(remote, "config", ...)`, so only the test's own repository is configured. Exclude one path in `.git/info/exclude`, write a file there and an untracked file elsewhere, and assert that `git.uncommitted(remote)` lists the untracked file alone. See the test fail without the flag.

`src/asdlc/cli.py` and `src/asdlc/domain/build.py` do not change: `read_start` and `task_stop` already call `uncommitted`, and `domain/build.py` turns a non-empty list into a refusal or a draft.

With `normal`, a folder that holds only untracked files is named as the folder. A user who has set `all` will see that where each file is named now. The spec chose this.

## Done when

- `uncommitted` passes `--untracked-files=normal` to `git status`, and its docstring says the user's setting does not change the answer.
- A test in `tests/io/test_git.py` sets `status.showUntrackedFiles` to `no` in its own repository and asserts that the untracked file is listed and the excluded one is not.
- That test was seen to fail without the flag.
- `src/asdlc/cli.py` and `src/asdlc/domain/build.py` are unchanged.
- `just check` passes.
