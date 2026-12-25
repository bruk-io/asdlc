---
kind: task
step: 3
delivers: [R1, R2, R3, R4, R5, R6]
depends: [01-ask-about-branch, 02-remove-stale-ref]
size: 5
---
# Task: task start, --resume and stop bring the task's branch in

## What to build

Step 3 of `intent/narrow-clone-sees-task-branch/plan.md`, delivering R1 to R6 of the spec beside it: in a single-branch or `--depth 1` clone, a task started there can be stopped and resumed there.

It uses `fetch_branch` in `src/asdlc/io/git.py` (the task `01-ask-about-branch`) and the deadline that `_fetched` in `src/asdlc/cli.py` gives back (the task `02-remove-stale-ref`).

In `src/asdlc/cli.py`, `task_start`, both with and without `--resume`, and `task_stop` call `git.fetch_branch(root, branch_of(id), <time left>)` after `_fetched` and before `read_start`, only when the repository has a remote named `origin`. When it gives False they fail with `could not fetch from the remote` and exit with `FAILED`, as `_fetched` does with `must`. `read_start` in that file, and `resume` and `stop` in `src/asdlc/domain/build.py`, do not change: they find the ref as they do in a full clone. The clone's `remote.origin.fetch` is not written to.

The spec records under C1 that an agent decided, in the owner's place, that asdlc may bring into a narrow clone the one branch of the task named in the command. If a person has since decided otherwise, the spec changes first.

In `tests/conftest.py`, let `clone_of` take extra `git clone` flags and the address to clone from, since `--depth 1` needs the origin as a `file://` address. Its defaults stay as they are.

This is a 5 because it rests on something not yet tried: whether a `--depth 1` clone holds enough history for the merges in `task stop` and `task start --resume`. `left` in `read_start`, a count of commits over `origin/main..<branch>`, may also read more than the branch's own there. The merge tests show it. If a `--depth 1` clone does not hold enough, the spec's design has no answer for it: stop, and take it back to the spec.

The plans of `resume-keeps-local-merge-work` and `refused-push-gives-real-reason` change `read_start`, the start and resume code and these tests. Build on what of theirs is on `main`.

## Done when

- A test in `tests/test_task_start.py` starts a task and then resumes it with `--resume` in a `--single-branch` clone, and another does so in a `--depth 1` clone over `file://`: each exits 0, leaves the checkout on the task's branch and the pull request a draft.
- Tests in `tests/test_task_stop.py` start a task, commit work and stop it in each of those two clones, and reach the outcome a full clone reaches.
- In both files and both clones, resume and stop also succeed after `main` and the task's branch have each moved on from another clone, so that commits the narrow clone did not have are merged.
- In both files and both clones, `--resume` and `task stop` are refused as not started after the task's branch is deleted on the remote, once the clone has had it.
- A test in `tests/test_task_start.py` shows that a `--depth 1 --no-single-branch` clone, and the full `remote` clone, know every branch of the remote after a `task` command, and no longer know one deleted there.
- `clone_of` in `tests/conftest.py` takes extra clone flags and an address, with its defaults unchanged.
- `just check` exits 0.
