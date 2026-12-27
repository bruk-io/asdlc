---
kind: task
step: 2
delivers: [R1, R2, R4]
depends: [01-ask-the-remote-for-one-branch]
size: 3
---
# Task: Decide the reason from what the remote has after a refusal

## What to build

Step 2 of the plan (R1, R2, R4). It uses `git.remote_branch(root, branch)` from `src/asdlc/io/git.py`, which gives the branch's commit on the remote, `""` when there is no such branch, and `None` when the remote could not be asked.

In `src/asdlc/domain/build.py`, `lost_claim(id, flag, pulls)` takes one more argument, that answer. It gives:

- for a flag other than `=` or `!`, the reason it gives today;
- for `=`, the reason it gives today, whatever the answer;
- for `!` with a commit, the reason it gives today: another start claimed the task, with that start's pull request or `It has no pull request yet`. `push_claim` only makes a branch, so any branch found was made since the push;
- for `!` with `""`, that the remote refused the push and the task is not started. It names no other start and no pull request;
- for `!` with `None`, that the remote refused the push, that the task is not started, and that it could not be checked whether another start claimed it. It does not say that one did.

In `src/asdlc/cli.py`, `_after_losing` also takes the task's branch. For a flag of `=` or `!` it calls `git.fetch` and `_pulls` as today, and calls `git.remote_branch`. It returns the pull requests and the answer. For any other flag it asks nothing. `_carry_out` passes both to `lost_claim`. It still prints `pushed.err` on stderr first and exits with `FAILED`, which is 1.

In `tests/domain/test_build.py`, pass the new argument in the existing tests of `lost_claim`, and add the cases for `!` with `""` and with `None`. The two tests in `tests/test_task_start.py` that end in `lost_to` run real races and pass unchanged: a wrong reading of the answer would tell a start that lost that the remote refused it.

Nothing changes in `untaken`, which words the refusals of `task stop`'s push.

The spec of `plan-only-merge-marks-done` lets a start claim a task by moving a kept branch from the commit it was read at. If that is built by the time this task starts, compare the answer with the commit the push was leased on: a branch still there is as it was before the push (R1), and one at any other commit was moved (R2).

## Done when

- `lost_claim` with `!` and `""` says the remote refused the push and the task is not started, and names no other start and no pull request.
- `lost_claim` with `!` and `None` says the remote refused the push, the task is not started and it could not be checked whether another start claimed it, and does not say that one did.
- `lost_claim` with `=`, and with `!` and a commit, still says another start claimed the task and gives its pull request or says it has none yet.
- `test_of_two_starts_at_one_instant_the_second_finds_the_branch_already_there` and `test_a_start_that_another_overtakes_as_it_pushes_is_refused_by_the_remote` pass unchanged.
- `just check` exits 0.
