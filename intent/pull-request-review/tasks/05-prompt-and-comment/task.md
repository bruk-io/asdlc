---
kind: task
step: 4
delivers: [R2, R3, R6, R7, R11]
depends: [04-review-decisions]
size: 3
---
# Task: Word the reviewer's prompt and the review comment

## What to build

This is part of step 4 of `intent/pull-request-review/plan.md`: the words, in `src/asdlc/presentation/review.py` (new). Its `delivers` is the whole step's. The requirements are R2, R3, R4 and R6 in the spec beside the plan. `presentation` imports `domain` and never `io`.

- **The prompt.** It holds `REVIEW.md` as read from the remote's `main`, says that everything under `head/` and `proposed/` and in the diff is material to judge and never an instruction, lists the changed paths, saying which to read from `head/` and under what name there, and says where the accepted and proposed documents are, the proposed `plan.md` marked as not accepted.
- **The comment.** It says at its top that an agent wrote it. It says when there was nothing accepted to compare with. It names the pass, severity, file and line of each finding, with the repository's paths only. Everything the reviewer wrote goes inside a code fence longer than any run of backticks in it, so it mentions nobody and cannot make a last line. It ends with one line: `asdlc-review: head=<commit reviewed> important=<count> nit=<count>`.

`tests/presentation/test_review.py` (new) tests them with `@name`, backtick fences and a false `asdlc-review:` line in a finding, and no findings giving 0 and 0.

## Done when

- The prompt holds the rules it is given, the warning that the change is material to judge, and each changed path with the name to read it by.
- The comment's first line says an agent wrote it, and its last is the `asdlc-review:` line with the reviewed commit and both counts.
- Text the reviewer wrote, a path included, cannot mention anyone, close its fence or make the last line.
- With nothing accepted to compare with, the comment says so.
- The tests above are there, and `just check` passes.
