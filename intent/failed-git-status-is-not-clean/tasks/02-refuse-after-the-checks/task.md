---
kind: task
step: 2
delivers: [R3]
depends: [01-refuse-on-first-read]
size: 2
---
# Task: Refuse when git cannot say what the checks left

## What to build

Step 2 of `intent/failed-git-status-is-not-clean/plan.md`. It builds on task `01-refuse-on-first-read`, which makes `git.uncommitted` hand back the paths and what git said, and adds the function in `src/asdlc/domain/build.py` that words the refusal.

- `src/asdlc/cli.py`: `task_stop` looks at the second value of the `git.uncommitted` call that follows the checks. When it is not None, the command fails with exit status 1 and the wording from that function. This comes before the `build.moved` check and before `_push`, so nothing is pushed, no comment is added and `_mark` is not called. The pull request is left as it was, and is not made a draft. What `_merge_in` merged into the local branch stays there.
- `tests/test_task_stop.py`: a new whole-command test puts `git config status.showUntrackedFiles bogus` in the checks on the remote's main with `checks_on_main`, builds a change and runs `stop`. It checks exit status 1, that the remote's branch is where it was, that there are no comments, that the pull request is still a draft, and that stderr holds the refusal. A second case starts from a pull request marked ready and checks that it is left ready.

The test depends on the setting that the check writes breaking `git status` and none of the git commands that run before the refusal.

## Done when

- When `git status` fails after the checks, `asdlc task stop` exits 1 and stderr holds the same refusal as for the first read.
- In that case nothing is pushed, no comment is added, and the pull request stays a draft or ready as it was.
- `tests/test_task_stop.py` has a case for a draft pull request and one for a ready pull request.
- A clean checkout still stops as before.
- `just check` exits 0.
