---
kind: task
step: 4
delivers: [R15]
depends: [03-branch-list]
size: 2
---
# Task: Comment on an item and send it back

## What to build

The first of two pieces of step 4 of the plan: `asdlc branch set <branch> --message <text>`, with or without `--sent-back`. Task 06 adds `--merged`.

In `src/asdlc/cli.py`, the command reads the item once, asks `src/asdlc/domain/review.py`, and posts through `comment` in `src/asdlc/io/github.py`, which is there. With `--sent-back`, the comment's last line is `asdlc: sent back <sha>`, with the item's newest commit. Task 03 reads that line, so the function that writes it and the one that reads it sit together in `domain/review.py`.

`domain/review.py` refuses `--sent-back` with no message, a message with nothing in it, no flag at all, and a branch that is no item. What GitHub says when it refuses is passed on, and the command exits 1.

Add the command to the README's table. Tests: `tests/domain/test_review.py` and `tests/test_review.py`.

It is a 2. The comment is posted by a function that is there.

## Done when

- `just check` passes, and its output is in the pull request.
- The comment is on the stand-in pull request, word for word.
- After `--sent-back`, `asdlc branch list` gives the item as sent back. After a new commit on its branch, it does not.
- Each refusal has a unit test, and posts nothing.
- When GitHub refuses the comment, its words are on stderr and the command exits 1.
