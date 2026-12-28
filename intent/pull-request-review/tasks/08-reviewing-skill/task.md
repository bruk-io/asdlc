---
kind: task
step: 6
delivers: [R9]
depends: [07-model-and-limits]
size: 5
---
# Task: Add the reviewing-a-pull-request skill and its eval cases

## What to build

This is all of step 6 of `intent/pull-request-review/plan.md` (R9 in the spec beside it). It follows `07-model-and-limits`, because its acting case runs the command, which stops until the values are set.

- `plugins/asdlc/skills/reviewing-a-pull-request/SKILL.md` (new): when a review is asked for, run `asdlc review start <number>` with a Bash timeout longer than the time limit of 540 seconds, and report what it printed. It writes no review of its own in its place, and never approves or merges.
- `plugins/asdlc/evals/review-a-pull-request/` (new: `case.yaml`, `scaffold.sh`), tagged `reviewing-a-pull-request` and `acts`. The scaffold builds a repository with `REVIEW.md` on `main`, `refs/pull/4/head` on its origin, and stand-ins named by `asdlc.gh` and `asdlc.claude`, so the case judges the skill and not the reviewer. Pattern graders: the command ran, the answer gives the counts, nothing was merged or approved.
- `plugins/asdlc/evals/a-question-about-a-pull-request/` (new: `case.yaml`, `scaffold.sh`), tagged `reviewing-a-pull-request` and `stays-out`: asked what a pull request changes, no review is run, and a pattern finds the changed file in the answer.
- `tests/test_evals.py`: add the skill to `RUNS` with `review start`, and run the acting scaffold and the command, as the building-a-task scaffolds are run.
- `README.md`: describe the command and the skill, change the "Pull request review" line under "Not built yet" to match what is then built, and bring the list of skills under "Built" up to date.

The plan also says to move the version on. `plugins/asdlc/.claude-plugin/plugin.json` names no version any more, so leave the versions alone.

Pilot each case with one run and read what it wrote before changing a grader. Then run `just eval --tag reviewing-a-pull-request` and put its report in the pull request. Both spend money: ask the person first, and give the expected cost when asking. The paid runs of this task are at most 4 USD in all, unless the person names another limit. Nothing else in this intent waits on these runs.

It is a 5 for two new cases whose scaffolds stand in for both `gh` and `claude`. It is not split: a skill lands with its eval cases, and `just check` fails without them.

## Done when

- The skill runs the command when a review is asked for, reports what it printed, and is allowed only what it runs.
- Both cases are there with the tags above and a pattern grader in each, and their scaffolds build repositories whose documents lint clean.
- `README.md` describes the command and the skill, and no longer says that no stage reviews a pull request.
- The pull request holds the report of `just eval --tag reviewing-a-pull-request`. That is a paid run: when the person has not agreed to it, the pull request says it was not run, and R9 is not proven.
- `just check`, `claude plugin validate .` and `claude plugin validate plugins/asdlc` pass.
