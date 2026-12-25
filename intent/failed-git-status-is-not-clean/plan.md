---
kind: plan
---
# Plan: A git status that fails is not read as a clean checkout

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/build.py
- src/asdlc/cli.py
- README.md
- tests/io/test_git.py
- tests/domain/test_build.py
- tests/test_task_start.py
- tests/test_task_stop.py

## Order of work

### Step 1: Keep a failed git status apart from a clean checkout, and refuse on the first read
- delivers: R1, R2, R4, R5

In `src/asdlc/io/git.py`, `uncommitted` runs `git status --porcelain -z --untracked-files=normal` itself, with `subprocess.run`, in place of calling `_git`, so that it has stderr. It hands back two plain values: the paths, and what git said. The second is None when git exited 0, and git's stderr, stripped, when it did not. None, and not an empty string, says it succeeded, because a failed git can print nothing. The paths are empty on a failure. `_git` does not change.

In `src/asdlc/domain/build.py`, `Found` gains a field `unreadable: str | None` beside `uncommitted`, holding what git said. A new function words the refusal from that text: git could not tell what is uncommitted, followed by what git printed. `_dirty` returns that refusal when `unreadable` is not None, and otherwise does what it does now. `start`, `resume` and `stop` already call `_dirty`, so their order of reasons does not change: a merge in progress on the task's branch is still answered first by `resume` and `stop`.

In `src/asdlc/cli.py`, `read_start` calls `git.uncommitted` once and fills both fields from it. `task_stop` also calls it after the checks: in this step it takes the paths from the pair and behaves as it does now. Step 2 changes that.

In `README.md`, the paragraph on `asdlc task start` that lists what it starts nothing with, and the paragraph on `asdlc task stop`, say that both refuse when git cannot say what is uncommitted.

Tests:

- `tests/io/test_git.py`: the tests of `uncommitted` take the pair. A new one sets `status.showUntrackedFiles=bogus` in its own repository, with an untracked file, and checks that the second value is not None and names the setting.
- `tests/domain/test_build.py`: `CLEAR` gains `unreadable=None`. New tests give `start`, `resume` and `stop` a `Found` with `unreadable` set, and check that each refuses, that the reason holds that text, and that it does not say "uncommitted changes". One gives an empty string and checks that it still refuses. One checks that `resume` and `stop` still answer a merge in progress first.
- `tests/test_task_start.py`: the expected `Found` for a repository with no remote gains `unreadable=None`.

### Step 2: Refuse when git cannot say what the checks left
- delivers: R3

In `src/asdlc/cli.py`, `task_stop` looks at the second value of the `git.uncommitted` call that follows the checks. When it is not None, the command fails with exit status 1 and the wording from step 1's function. This comes before the `build.moved` check and before `_push`, so nothing is pushed, no comment is added and `_mark` is not called. What `_merge_in` merged into the local branch stays there.

In `tests/test_task_stop.py`, a new test puts `git config status.showUntrackedFiles bogus` in the checks on the remote's main with `checks_on_main`, builds a change and runs `stop`. It checks exit status 1, that the remote's branch is where it was, that there are no comments, that the pull request is still a draft, and that stderr holds the refusal. A second case starts from a pull request marked ready and checks that it is left ready.

## Risks

- The return type of `uncommitted` changes. It has two callers, `read_start` and the call after the checks in `task_stop`, both in `src/asdlc/cli.py`. A caller that kept the pair as the paths would see a non-empty value for a clean checkout and refuse it, against R5. The existing whole-command tests of a clean start and stop would fail.
- Step 2 is the riskiest: its refusal sits between the checks and the push. Its test depends on the setting that the check writes breaking `git status` and none of the git commands that run before the refusal.
- That `status.showUntrackedFiles=bogus` makes `git status` fail even with `--untracked-files=normal` on the command line is what the intent reports. It was not reproduced while writing this plan. The test in `tests/io/test_git.py` in step 1 is the first thing to run: if git does not fail, the tests need another way to make it fail.
- At the time of writing, open pull requests for other tasks change the same files: #320 (`domain/build.py`), #324 (`cli.py`, `README.md`) and #325 (`cli.py`, `io/git.py`, `tests/io/test_git.py`). Whoever builds this may have to merge main and resolve.
- The spec raises no areas of concern and carries no open questions.

## Proof

- R1: in `tests/domain/test_build.py`, `start` and `resume` refuse a `Found` with `unreadable` set, with `Stop.REFUSED`, which is exit status 1. `task_start` raises on a refusal before it switches, commits, pushes or opens anything, and the existing `test_a_start_that_is_refused_says_why_and_makes_nothing` and `test_a_resume_that_is_refused_says_why_and_changes_nothing` in `tests/test_task_start.py` cover that path.
- R2: in `tests/domain/test_build.py`, `stop` refuses a `Found` with `unreadable` set. `task_stop` raises on that refusal before `_merge_in`, the checks, the push and the comment.
- R3: the new whole-command test in `tests/test_task_stop.py`.
- R4: the domain tests in `tests/domain/test_build.py` check that the reason holds what git said and does not say "uncommitted changes". The test in `tests/io/test_git.py` checks that what git printed is handed back.
- R5: the existing clean start, resume and stop tests in `tests/test_task_start.py` and `tests/test_task_stop.py`, and `test_a_clean_checkout_has_nothing_uncommitted` in `tests/io/test_git.py`, pass.
- All of it: `just check` exits 0.
