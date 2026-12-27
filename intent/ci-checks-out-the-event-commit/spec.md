---
kind: spec
---
# Spec: CI checks out the branch by name, so a result can be recorded on a commit it never tested

## Requirements

### R1: A CI run for a pull request tests the event's head commit

This holds when the branch has moved since the event, both for a run that reaches its checkout late and for a failed job that is run again.

### R2: A CI run for a push to `main` tests the commit that was pushed

This holds when `main` has moved since the push.

### R3: CI on a pull request runs `asdlc branch check` on the pull request's branch

The branch it judges ends at the commit the run tests.

### R4: The CI checkout holds the full history

## Design

One file changes, `.github/workflows/ci.yml`.

- The checkout step's `ref` becomes `${{ github.event.pull_request.head.sha || github.sha }}`: the pull request's head commit on a `pull_request` event, and the pushed commit on a `push` event. The head commit is named because the run is recorded against it, and `github.sha` on a `pull_request` event is a different commit, GitHub's trial merge. `fetch-depth: 0` stays.
- A checkout by commit leaves HEAD on no branch. `asdlc branch check` is given the branch's name and looks it up with `git rev-parse --verify`, which does not find a branch known only as `origin/<name>`. So a step after the checkout makes a local branch at the checked-out commit and switches to it: `git switch --force-create "${GITHUB_HEAD_REF:-$GITHUB_REF_NAME}"`. The later steps then run on a named branch, as they do now.
- The guard step stays as it is. It passes `$GITHUB_HEAD_REF`, which is now the local branch at the event's commit.
- The comment above the checkout step says that the event's commit is checked out, and why.

No requirement in force is replaced.

A run that cannot fetch its event's commit, for example after a force push has left that commit on no branch, is expected to fail at the checkout and not to test another commit. This was not tried.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| `asdlc branch check` still runs in CI on a pull request, judging the pull request's branch. | R3 |
| The checkout keeps the full history that the guard and the tests use. | R4 |

## Open questions from intent

## Areas of concern
