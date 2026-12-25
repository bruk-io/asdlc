---
kind: plan
---
# Plan: A push the remote refuses for its own rules is reported as another start having claimed the task

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/build.py
- src/asdlc/cli.py
- tests/io/test_git.py
- tests/domain/test_build.py
- tests/test_task_start.py

## Order of work

### Step 1: Ask the remote for one branch

In `src/asdlc/io/git.py`, add `remote_branch(root: Path, branch: str) -> str | None` beside `push_claim`. It runs `git ls-remote origin refs/heads/<branch>` and gives three answers: the branch's commit, `""` when the remote has no such branch, and `None` when git exits with anything but 0, which is when the remote could not be asked. Take only the line whose ref is exactly `refs/heads/<branch>`, since `ls-remote` patterns also match the end of a longer ref. Run it as `push_claim` runs git, with `stdin=subprocess.DEVNULL` and `GIT_TERMINAL_PROMPT=0`, so it never asks for credentials. It does not read `refs/remotes/origin`.

In `tests/io/test_git.py`, on the `remote` fixture, check all three answers: a branch that is on the remote, one that is not, and a remote URL set to a folder that does not exist (as `test_a_push_to_a_remote_that_is_gone_says_so_and_answers_nothing` does). Also check that a branch another clone pushed, which this clone has not fetched, is found.

This is groundwork: step 2 uses it.

### Step 2: Decide the reason from what the remote has after a refusal
- delivers: R1, R2, R4

In `src/asdlc/domain/build.py`, `lost_claim` takes one more argument, the answer of `remote_branch`: a commit, `""` or `None`. It gives:

- for a flag other than `=` or `!`, the reason it gives today;
- for `=`, the reason it gives today, whatever the answer;
- for `!` with a commit, the reason it gives today: another start claimed the task, with that start's pull request or `It has no pull request yet`. `push_claim` only makes a branch, so any branch found was made since the push;
- for `!` with `""`, that the remote refused the push and the task is not started. It names no other start and no pull request;
- for `!` with `None`, that the remote refused the push, that the task is not started, and that it could not be checked whether another start claimed it. It does not say that one did.

In `src/asdlc/cli.py`, `_after_losing` also takes the task's branch. For a flag of `=` or `!` it calls `git.fetch` and `_pulls` as today, and calls `git.remote_branch`. It returns the pull requests and the answer. For any other flag it asks nothing. `_carry_out` passes both to `lost_claim`. It still prints `pushed.err` on stderr first and exits with `FAILED`, which is 1.

Change the three tests of `lost_claim` in `tests/domain/test_build.py` to pass the new argument, and add the cases for `!` with `""` and with `None`, asserting that neither says another start claimed the task and neither gives a pull request link.

The domain and `cli.py` change together, so `just check` passes at the end of the step.

### Step 3: Run a start against a remote that refuses it
- delivers: R3

In `tests/test_task_start.py`, add a test on the `remote` and `gh` fixtures with a `pre-receive` hook in `origin(remote) / "hooks"` that prints a line of its own to stderr and exits 1. Take `everything(remote, gh)` before the start. Check with `failed` that the output holds the hook's line and the reason that the remote refused the push, and that it does not say `another start claimed`. Then check that `everything(remote, gh)` is as before, the checkout is on `main`, `branches(remote)` holds no task branch, the remote has no such branch and `opened(gh)` is empty.

No change to the code is expected here: a failed start is already put back. If the test shows otherwise, fix it in `src/asdlc/cli.py`. The two tests that end in `lost_to` stay as they are and cover a start that loses to another start.

## Risks

- Step 2 is the riskiest: a wrong reading of the answer would tell a start that lost that the remote refused it. The two tests that end in `lost_to` run real races and have to pass unchanged.
- C1: when the push is refused and the remote then cannot be asked, a start that did lose cannot say so. The spec records the decision: R4, say that it cannot tell.
- `ls-remote` asks the remote's fetch URL and the push goes to its push URL. Where the two are set to different repositories, the answer is about the wrong one.
- If another start makes the branch and takes it off again between the refusal and the question, the refusal reads as the remote's own. The spec's design accepts this.
- The spec of `plan-only-merge-marks-done` lets a start move a kept branch. When this plan was written it had no plan on `main`. Whichever of the two is built second has to compare the answer with the commit the push was leased on: a branch still there is R1, one at another commit is R2. If that one is already built when step 2 starts, step 2 does this comparison.

## Proof

- R1: the `!` with `""` case in `tests/domain/test_build.py`, and the hook test of step 3 in `tests/test_task_start.py`, which also shows the remote's line on stderr and exit status 1.
- R2: `test_of_two_starts_at_one_instant_the_second_finds_the_branch_already_there` and `test_a_start_that_another_overtakes_as_it_pushes_is_refused_by_the_remote` in `tests/test_task_start.py` pass unchanged, and `test_a_start_that_lost_the_claim_names_the_pull_request_of_the_one_that_won` in `tests/domain/test_build.py`.
- R3: the hook test of step 3 in `tests/test_task_start.py`.
- R4: the `!` with `None` case in `tests/domain/test_build.py`, and the test in `tests/io/test_git.py` that a remote which cannot be asked gives `None`.
- All of it: `just check` exits 0.
