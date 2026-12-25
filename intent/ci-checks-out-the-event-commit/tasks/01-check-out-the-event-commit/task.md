---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 2
---

# Task: Check out the event's commit on a branch named as the event's

## What to build

Step 1 of the plan: CI tests the event's commit, on a branch with the event's branch name. All of it is in the job `check` of `.github/workflows/ci.yml`.

- In the `actions/checkout@v7` step, change `ref: ${{ github.head_ref || github.ref_name }}` to `ref: ${{ github.event.pull_request.head.sha || github.sha }}`. The order matters: on a `pull_request` event `github.sha` is GitHub's trial merge, not the head commit. Keep `fetch-depth: 0`.
- Directly after that step, before `astral-sh/setup-uv`, add a step that runs `git switch --force-create "${GITHUB_HEAD_REF:-$GITHUB_REF_NAME}"`. A checkout by commit leaves HEAD on no branch, and `asdlc branch check` looks its target up with `git rev-parse --verify` (`has_branch` in `src/asdlc/io/git.py`), which does not find a branch known only as `origin/<name>`. Without the step, or with a name other than `$GITHUB_HEAD_REF`, "Guard the branch" fails with `no branch '<name>'`.
- Leave the step "Guard the branch" as it is.
- Rewrite the comment above the checkout step to say that the event's commit is checked out, because GitHub records the run against it and the branch may have moved since, and that the full history is still needed by the guard and the tests.

No test is added: no test in `tests/` reads the workflow, so it is shown by the runs on GitHub.

To show R1, take a run of this task's pull request whose head commit is A, push a further commit to the branch, then run A's job again (`gh run rerun <run-id>`). R2 can only be shown after the merge: once `main` has moved past a pushed commit, run that commit's `ci` run again, and the checkout step's log shows that commit.

A run whose event commit is no longer on any branch, for example after a force push, is expected to fail at the checkout. This was not tried.

## Done when

- The checkout step's `ref` is `${{ github.event.pull_request.head.sha || github.sha }}` and it still has `fetch-depth: 0`.
- A step directly after the checkout, before `astral-sh/setup-uv`, switches to a local branch named for the event's branch.
- The comment above the checkout step says the event's commit is checked out and why, and that the full history is needed.
- The log of the job for head commit A, run again after the branch moved, shows A checked out.
- In a run of the pull request, the new step's log shows the switch to the pull request's branch, and "Guard the branch" then runs and passes.
- The checkout step's log shows a `git fetch` with no `--depth`.
- `just check` passes.
