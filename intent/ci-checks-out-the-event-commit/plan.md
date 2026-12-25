---
kind: plan
---
# Plan: CI checks out the branch by name, so a result can be recorded on a commit it never tested

## Files that change

- .github/workflows/ci.yml

## Order of work

### Step 1: Check out the event's commit and put it on a branch with the event's branch name
- delivers: R1, R2, R3, R4

All of this is in the job `check` of `.github/workflows/ci.yml`.

- In the `actions/checkout@v7` step, change `ref: ${{ github.head_ref || github.ref_name }}` to `ref: ${{ github.event.pull_request.head.sha || github.sha }}`. On a `pull_request` event that is the pull request's head commit, and on a `push` event it is the pushed commit. Keep `fetch-depth: 0`.
- Directly after that step, before `astral-sh/setup-uv`, add a step that runs `git switch --force-create "${GITHUB_HEAD_REF:-$GITHUB_REF_NAME}"`. A checkout by commit leaves HEAD on no branch, and `asdlc branch check` looks its target up with `git rev-parse --verify` (`has_branch` in `src/asdlc/io/git.py`), which does not find a branch known only as `origin/<name>`.
- Leave the step "Guard the branch" as it is: `uv run asdlc branch check "$GITHUB_HEAD_REF"` then judges the local branch at the event's commit.
- Rewrite the comment above the checkout step to say that the event's commit is checked out, because GitHub records the run against it and the branch may have moved since, and that the full history is still needed by the guard and the tests.

## Risks

- There is one step, so it is the riskiest. No test in `tests/` reads the workflow, so `just check` does not show that it is right. It is shown by the runs on GitHub.
- Without the new step, or with a branch name in it that differs from `$GITHUB_HEAD_REF`, "Guard the branch" fails with `no branch '<name>'`.
- `github.sha` on a `pull_request` event is GitHub's trial merge and not the head commit, so the order of the two values in `ref` matters.
- A run whose event commit is no longer on any branch, for example after a force push, is expected to fail at the checkout. The spec says this was not tried.

The spec lists no areas of concern.

## Proof

No test is added: the spec's design changes the workflow alone. A person reads the GitHub Actions logs.

- R1: on the pull request that builds this, take a run whose head commit is A, push a further commit to the branch, then run A's job again (`gh run rerun <run-id>`). The checkout step's log shows A checked out, not the newer tip. A run that reaches its checkout late gets the same `ref` from the same event, so the same log line covers it.
- R2: after the change is merged and `main` has moved past a pushed commit, run that commit's `ci` run again. The checkout step's log shows that commit.
- R3: in a pull request's run, the log of the new step shows the switch to the pull request's branch, and then "Guard the branch" runs and passes.
- R4: the checkout step's log shows a `git fetch` with no `--depth`, and `ci.yml` still has `fetch-depth: 0`.
- `just check` passes, to show nothing else changed.
