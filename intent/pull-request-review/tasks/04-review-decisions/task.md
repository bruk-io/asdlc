---
kind: task
step: 4
delivers: [R2, R3, R6, R7, R11]
depends: [01-try-the-reviewers-command, 03-review-folder]
size: 5
---
# Task: Decide how the reviewer is run and whether its review finished

## What to build

This is part of step 4 of `intent/pull-request-review/plan.md`: the decisions, as pure functions in `src/asdlc/domain/review.py`. The wording is `05-prompt-and-comment` and the command is `06-review-start-command`. Its `delivers` is the whole step's. The requirements are R2, R3, R6, R7 and R11 in the spec beside the plan.

- **The pull request.** From the pull request as read (head branch, head commit, base, state) and the fetched commit: refuse one that is not open, one whose base is not `main`, and one whose fetched commit is not the head GitHub named.
- **The rules.** Refuse when `main` holds no `REVIEW.md`: the repository cannot be reviewed (C4 in the spec, decided as proposed).
- **The limits.** One record holds the model, the spending limit, the time limit and the diff limit, handed to the decisions as data. Give it no values: `07-model-and-limits` does. While any is unset, refuse before the reviewer is run. Refuse a diff over the diff limit.
- **The reviewer's arguments and environment,** as `docs/review-isolation.md` records them, with the model and the spending limit from the record. `command` and `environment` in `src/asdlc/domain/evals.py` show the shape.
- **The answer.** It holds `complete`, the files read, and the findings, each with `pass`, `severity`, `file`, `line` and `text`; give the JSON schema handed to `--json-schema`. Map each path under `head/` in the findings and the files read back to the repository's path, through the table from `03-review-folder`. A finding in a deleted path names it as `diff.patch` does. A finding that names neither is an answer of the wrong shape.
- **Whether it finished (R7).** Only when the reviewer ended without error, the answer has the required shape, it says it is complete, and the files it says it read include `diff.patch` and, from `head/`, every changed path that is a text file or a symbolic link at the reviewed commit. `diff.patch` alone covers a deleted path (the old path of a rename too), a submodule and a binary file. Tell these apart from the commit's own tree and bytes, never from `.gitattributes`: a binary file holds a NUL byte or is not UTF-8.

`tests/domain/test_review.py` tests each refusal on plain data, and the exact arguments and environment.

It is a 5 for the number of refusals and the shape of an answer from outside the repository. It was split from the rest of step 4 already, and is not split again: the arguments and the answer are the two ends of one call to the reviewer.

## Done when

- Each refusal above is a pure function's result with its reason, and has a unit test, including a changed file left off the list of files read and a deleted path covered by `diff.patch`.
- The exact arguments and environment match `docs/review-isolation.md`, and have a test.
- A record with any value unset is refused, and a test that sets the values sees the model and the spending limit reach the arguments and the diff limit reach the diff check.
- `just check` passes.
