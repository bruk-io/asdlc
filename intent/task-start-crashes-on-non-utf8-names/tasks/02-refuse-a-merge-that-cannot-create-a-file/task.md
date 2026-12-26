---
kind: task
step: 2
delivers: [R2, R6]
depends: [01-refuse-a-switch-that-left-a-file-out]
size: 5
---
# Task: Refuse a resume whose merge cannot create a file, and say what it left

## What to build

This task is step 2 of `intent/task-start-crashes-on-non-utf8-names/plan.md`; R2 and R6 are in `spec.md` beside it. When the merge of `asdlc task start --resume` cannot create a file (on a file system that cannot write its name), git exits non-zero, moves no branch and leaves no merge in progress, but can leave the merge's other files changed or untracked. The command refuses, removes none of them, and says what it left. It builds on task 01, which adds `build.uncreated`, the `Ran` return of the switch functions, the noting of `was` for a resume and the `tests/conftest.py` helper that makes git fail to create a file. It is a 5 because it is the one path that leaves a person's checkout changed (the spec's area of concern C1, an exception accepted with the spec), so what the command prints is all the person has to go on. It is not split: the merge's stderr, the putting back and the report all serve the one refusal of R6, and none of them meets it alone.

In `src/asdlc/io/git.py`, `merge` returns a `Ran` as the switch functions do and runs with `LC_ALL=C`. Its comment saying git's output is never decoded changes with it: stderr is decoded with replacement.

In `src/asdlc/cli.py`:

- `_merge_in` tests `git.merge(root, ref).ok`, and prints git's stderr before its refusal that git would not merge.
- `_carry_on` also returns whether the merge was stopped by a file git could not create: it exited non-zero, `git.merging(root)` is false and `build.uncreated` is true of its stderr. It prints git's message and does not raise, so the caller puts the checkout back and then reports. It keeps its order, the pull request and then the merge.
- When the merge fails for another reason and leaves no merge in progress, `_carry_on` prints git's message and raises as now, and the reason no longer gives an unset committer as its only cause.
- `task_start`, on a stopped merge, calls `_put_back` as for any failure (outside the `try`, so it runs once), then reads `git.uncommitted` and fails with the reason below. Nothing is cleaned up: no `git reset --hard` and no `git clean`.
- `_put_back` moves the branch only when it is not at `commit` already. A merge that failed moved no branch, and when `switch_back` could not leave the task's branch, `git branch --force` on a checked-out branch fails and would warn that the branch could not be put back.
- The docstring of `task_start`, which is its help, says what a `--resume` whose merge cannot create a file leaves.

In `src/asdlc/domain/build.py`, add a function that takes the branch and the uncommitted paths and returns the reason: that git could not create a file as it merged, that the pull request is left a draft, and each path left uncommitted. When `git.uncommitted` could not answer, the reason says that and what git said. `_put_back` already says when it could not put the checkout back.

In `README.md`, in the paragraph on `asdlc task start --resume`, add one sentence: a resume whose merge cannot create a file is refused, and can leave files uncommitted.

Tests:

- `tests/domain/test_build.py`: the reason with no path, with several and with an unreadable status.
- `tests/io/test_git.py`: change the assertions on `merge` to `.ok`; a merge given the bad name is not ok, leaves no merge in progress and has the replacement character in `err`.
- `tests/test_task_start.py`: the cases under "Done when".

## Done when

- A `--resume` with a commit on each side, where the remote's branch brings in the bad name and one other new file, passes `ran_without_traceback`, exits 1, and leaves the local branch at its commit, the remote's branch unchanged, no merge in progress, the pull request a draft and the checkout back where it was.
- In that case stderr holds git's words and `api/caf`, the replacement character, `.py`, names the new file and says the draft is left.
- That case is run once from a pull request that was ready and once from a branch with none.
- A further case, where `main` tracks the new file with other content, stays on the task's branch, and stderr says the checkout could not be put back and has no warning about the branch.
- A resume whose merge fails for another reason with no merge in progress prints git's message, and its reason does not give an unset committer as its only cause.
- The `task_start` docstring and the `README.md` paragraph on `--resume` say what such a resume leaves.
- The tests of the reason and of `merge` described above are there.
- `just check` passes.
