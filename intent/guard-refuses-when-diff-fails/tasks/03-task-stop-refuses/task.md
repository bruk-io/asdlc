---
kind: task
step: 3
delivers: [R5, R6, R7, R8]
depends: [01-branch-check-refuses]
size: 3
---
# Task: asdlc task stop refuses when the diff fails, at both reads

## What to build

Step 3 of the plan: have `asdlc task stop` refuse when what the branch changed could not be worked out, at both times it reads it. Task 01 has `changed_since` in `src/asdlc/io/git.py` give the files and what git said when `git diff` failed, and adds `undiffed(branch, ref, said)` to `src/asdlc/domain/guard.py`.

- In `src/asdlc/cli.py`, `_guarded`, which `task_stop` calls before it merges the remote's `main`, calls `_fail(undiffed(branch, git.REMOTE_MAIN, said), FAILED)` when the diff failed, before the test for no changed file.
- In `task_stop`, the read after `main` is merged in does the same, before `build.plan_only`, so before any check, push, comment or change to the pull request.

Tests in `tests/test_task_stop.py`, on the `started` fixture:

- First read: replace the remote's `main` with a commit of the same files and no history in common, so the diff has no merge base. A `--depth 1` clone is not used, because whether `task stop` reaches this read in one was not tried.
- Second read: after a merge of `main` git has a merge base, so no real repository state is known that fails only this read. The test wraps `asdlc.io.git.changed_since` so that the first call runs for real and the second gives a failure.
- A branch that changes nothing is told it changes no file, by the existing test or a new one.

## Done when

- At each of the two reads, a failed diff makes `asdlc task stop` exit 1.
- Its message gives what git printed and does not say the branch changes no file.
- At each of the two reads, the remote's task branch does not move, the pull request stays a draft and no comment is added.
- At the second read, no check is run.
- `asdlc task stop` on a branch that changes nothing still says it changes no file.
- `just check` exits 0.
