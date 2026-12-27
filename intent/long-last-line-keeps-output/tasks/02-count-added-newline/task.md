---
kind: task
step: 2
delivers: [R4]
depends: [01-end-of-last-line]
size: 2
---
# Task: Count the newline added after an output

## What to build

Step 2 of `intent/long-last-line-keeps-output/plan.md`. `_fenced` in `src/asdlc/presentation/pull.py` adds a newline after an output that does not end with one, and `_comment` in `src/asdlc/cli.py` measures the rest of the comment with every output empty, which does not count it. In `_comment`, take `len(outputs)` from `room` as well. `_fenced` does not change.

In `tests/test_task_stop.py`, add a test whose check, set with `checks_on_main`, prints one line longer than `build.ROOM` (`ROOM` in `src/asdlc/domain/build.py`) with no final newline. That file already has a helper named `build`, so import `ROOM` under a name that does not collide with it.

This depends on task 01-end-of-last-line, which makes `_cut` show the end of such a line.

## Done when

- `_comment` takes one character from the room for each output.
- The new test asserts that the comment holds the end of the line and `and the start of one`, is no longer than `ROOM`, and does not hold `the middle of this comment is cut`.
- `just check` passes.
