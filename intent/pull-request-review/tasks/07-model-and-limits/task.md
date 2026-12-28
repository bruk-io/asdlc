---
kind: task
step: 5
delivers: [R8, R12]
depends: [02-review-rules, 06-review-start-command]
size: 3
---
# Task: Set the reviewer's model and limits and run one real review

## What to build

This is all of step 5 of `intent/pull-request-review/plan.md` (R8 and R12 in the spec beside it).

The plan has this step wait on C5. It was decided as the spec proposes, by the agent working for the owner, in the owner's place:

- model `sonnet`;
- 2 USD a review;
- 540 seconds;
- a diff of at most 400,000 bytes.

The review runs on the person's machine with their existing Claude Code login and `gh`, so there is no new secret. These values are placeholders in the spec and none was measured.

Put them into the record in `src/asdlc/domain/review.py`, and test them in `tests/domain/test_review.py`. Then run one real review by hand, with `uv run asdlc review start <number>`, on an open pull request against `main` with a bug planted in it, which is not to be merged. Put its comment, its cost and whether the bug was found in this task's pull request.

The real review is a paid run and posts a comment under the person's account. Ask the person before it.

## Done when

- The record holds the four values above, and a test names each.
- A diff over 400,000 bytes is refused, and the reviewer's arguments name `sonnet` and a limit of 2 USD.
- This task's pull request holds the comment of one real review, its cost and whether the planted bug was found. That is a paid run: without it this task is not done, and `08-reviewing-skill` and `09-when-to-review` wait.
- When the nested run could not sign in or did not finish, the pull request says so and the task is not done.
- `just check` passes.
