---
kind: plan
---
# Plan: With showUntrackedFiles=no, task stop marks a pull request ready while a needed file is unpushed

## Files that change

- src/asdlc/io/git.py
- tests/io/test_git.py

## Order of work

### Step 1: Ask git for untracked files whatever the user's setting is
- delivers: R1, R2, R3, R4

In `src/asdlc/io/git.py`, `uncommitted` runs `git status --porcelain -z`. Add `--untracked-files=normal` to that command, and say in the docstring that the user's `status.showUntrackedFiles` does not change the answer. Nothing is written to any git configuration, and the parsing of the entries stays as it is.

In `tests/io/test_git.py`, add a test beside `test_what_is_uncommitted_is_changed_staged_and_untracked_and_not_ignored`. On the `remote` fixture, set `status.showUntrackedFiles` to `no` with `run_git(remote, "config", ...)`, so only the test's own repository is configured. Exclude one path in `.git/info/exclude`, write a file there and an untracked file elsewhere, and assert that `git.uncommitted(remote)` lists the untracked file alone. See the test fail without the flag.

`src/asdlc/cli.py` and `src/asdlc/domain/build.py` do not change. `read_start` calls `uncommitted` for what `task start` and `task stop` decide on, `task_stop` calls it again after the checks, and `_dirty` and `outcome` in `domain/build.py` already turn a non-empty list into a refusal and a draft.

## Risks

- A user who has set `status.showUntrackedFiles=all` will see a folder of untracked files named as the folder, in the refusal and in the comment, where each file is named now. The spec chose this.
- The one step is small. Its risk is a test that passes without the flag, for example one that sets the setting somewhere git does not read for that repository, so the test is run without the flag first.

## Proof

- R1: the new test in `tests/io/test_git.py` shows the untracked file is listed with the setting at `no`. `tests/test_task_stop.py::test_an_untracked_file_refuses_the_stop` shows that a listed untracked file refuses the stop.
- R2: the same new test, for what `uncommitted` lists after the checks. `outcome` in `src/asdlc/domain/build.py` makes a non-empty list a draft, which `tests/domain/test_build.py::test_a_pull_request_is_ready_only_when_nothing_failed` covers, and a person reads that `task_stop` in `src/asdlc/cli.py` passes it `git.uncommitted(root)`.
- R3: the same new test. `tests/domain/test_build.py` holds the refusals of a start and of a resume for a non-empty `uncommitted`, and `read_start` fills it from `git.uncommitted`.
- R4: the same new test asserts that the excluded file is not listed.
- `just check` passes.
