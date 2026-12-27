---
kind: task
step: 8
delivers: [R17]
depends: [04-measure-show, 07-rate-and-record]
size: 5
---
# Task: Five cases, one real run, and the docs

## What to build

Step 8 of the plan: five cases from this repository's merged tasks, one run first and read, then the rest, all inside $15. Run one case first and read it. Any run again after fixing a case counts inside the same $15. Stop and go to the owner if $15 would be passed or a case fails because of the isolation. Then three measures checked by hand against git; `README.md`, and `CLAUDE.md`'s Words saying which `eval` is which.

It is a 5: real runs, whose cost and results nobody knows. It is not split, because the docs describe what the run showed.

## Done when

- Five cases are under `.asdlc/evals/`, and the suite ran once under $15 with its pass rate and cost in the pull request.
- Three measures are checked by hand, with the working shown.
- `README.md` and `CLAUDE.md` are updated.
- `just check` passes.
