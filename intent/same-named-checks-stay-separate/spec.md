---
kind: spec
---
# Spec: Check runs with the same name from different workflows are merged, hiding a failure

## Requirements

### R1: A failed check counts against `first-pass-ci` when a check of the same name from another workflow passed on the same commit

On a build's judged commit, two workflows each have a check named `check`. One passed and the other failed. The build counts as not passed, whichever of the two started first.

### R2: A re-run of a check does not replace its first result in `first-pass-ci`

On a build's judged commit, a check failed and its re-run passed: the build counts as not passed. A check passed and its re-run failed: the build counts as passed.

## Design

`_first_ci` in `src/asdlc/domain/measures.py` keeps the earliest run of each name. It changes to keep the earliest run of each name in each check suite.

A GitHub check run names the check suite it belongs to, as `check_suite.id`. Read for this repository on 2026-12-25:

- On `b9ba53a7`, where a GitHub Actions workflow run was on its second attempt, the failed first `check` and the passing second one had the same suite, 140084151389, which is also the workflow run's `check_suite_id`. So the suite and the name together still say which runs are re-runs of one check.
- A workflow run has one check suite of its own, so two workflow runs on one commit have different suites.

The changes:

- `src/asdlc/io/github.py`: `_check_runs` hands back the suite's id with each run, as `(name, conclusion, started, suite)`. It already asks with `filter=all`, so both attempts are listed. A run that gives no suite id makes the commit's runs None, as a run with no id of its own does, so no number is printed from runs that cannot be told apart.
- `src/asdlc/domain/measures.py`: `Checks` gains the suite, and `_first_ci` keys the first results on `(suite, name)`. Which conclusions pass, and when a commit has finished checks, are unchanged.
- `src/asdlc/cli.py` passes the rows through and does not change.
- `tests/domain/test_measures.py`, `tests/io/test_github.py` and `tests/test_cli.py`: their check runs gain a suite, and the domain tests gain the two cases of R1 and R2.

This needs no further request to GitHub. Keying on the app instead of the suite was not taken: two GitHub Actions workflows have the same app.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: When one workflow is triggered by both push and pull request, do its two runs of a check count as two checks or as one?
- answer: carried

Neither the intent nor the code says. Carried to C1, where it is decided.

## Areas of concern

### C1: Whether a second run of the same workflow, started by another event, is another check is not decided
- owner: asdlc-loop

A push and a pull request each start a workflow run of their own, with its own check suite. The design therefore counts their two `check` runs as two checks, and a failure in either counts against the commit. The same follows when a new event starts the same workflow on the same commit again, such as a pull request being reopened: it is not treated as a re-run, so a failure in it counts although the first run passed.

**Decided 2026-12-25 by an agent in the owner's place:** count them as two, as the design does.

Reason: each is a run GitHub started on its own, and no failure is hidden.

Not taken: counting them as one check, by reading `workflow_id` with `check_suite_id` from the commit's workflow runs at one more request for every judged commit.

### C2: Two checks of the same name in one check suite are still merged
- owner: asdlc-loop

The intent's problem also names a repository that reuses job names. Where two jobs of one workflow share a name, their runs share a suite and a name, so they still read as one check and its re-run, and a failure in the later one stays hidden. The same holds for any other app that puts two checks of one name in one suite. The intent's first outcome speaks of another workflow, which R1 meets. That a re-run by an app other than GitHub Actions keeps its suite was not tried.

**Decided 2026-12-25 by an agent in the owner's place:** accept this limit.

Reason: a check run's name and suite do not tell these apart from a re-run.

Not taken: reading each workflow run's jobs to tell them apart, at more requests for every judged commit.
