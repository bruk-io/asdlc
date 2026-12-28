---
kind: task
step: 2
delivers: [R1]
size: 2
---
# Task: Write the review rules in REVIEW.md

## What to build

This is all of step 2 of `intent/pull-request-review/plan.md` (R1 in the spec beside it).

Write `REVIEW.md` (new) at the repository's root. It holds:

- the three passes: bugs, security, and departures from the accepted spec and plan;
- the two severities, Important and Nit, and what makes each;
- that a weakened check or test is Important;
- that a change to `REVIEW.md`, or to any code, prompt or skill that runs the review, is Important, whichever file it is in. Name these as examples and not as the whole list: `src/asdlc/domain/review.py`, `src/asdlc/io/review.py`, `src/asdlc/presentation/review.py`, the `review` command in `src/asdlc/cli.py`, `program` and `run` in `src/asdlc/io/evals.py`, the pull request read and `comment` in `src/asdlc/io/github.py`, and `plugins/asdlc/skills/reviewing-a-pull-request/`. Some of these do not exist until later tasks build them;
- that a departure from the plan which the same pull request records in `plan.md`, with the reason, is not a finding, and that a departure from the spec is a finding whatever `plan.md` says.

Leave out what `just check` and CI already enforce. Version 1's file, in git history (`git log --all -- REVIEW.md`), may be a starting point; its paths and requirement ids are not today's.

It has to be on `main` before anything can be reviewed against it.

## Done when

- `REVIEW.md` at the root names the three passes and the two severities and says what makes each.
- It says a weakened check or test, and a change to the rules or to what runs the review, are Important.
- It says both rules about departures as R1 does.
- A person has read it against R1.
- `just check` passes.
