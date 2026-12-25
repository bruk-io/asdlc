---
kind: plan
---
# Plan: A check whose last output line exceeds its share of the comment shows no output at all

## Files that change

- src/asdlc/domain/build.py
- src/asdlc/cli.py
- tests/domain/test_build.py
- tests/test_task_stop.py

## Order of work

### Step 1: Show the end of a last line that does not fit
- delivers: R1, R2, R3

Change `_cut` in `src/asdlc/domain/build.py`. `fitted`, which calls it with each output's share, does not change.

- An output no longer than its share is returned as it is, as now.
- Otherwise split it with `splitlines(keepends=True)`, take the length of `[<all lines> lines cut]\n` from the share, and keep whole lines from the end while they fit, as now. When what is kept holds text (something other than whitespace), return it under `[<cut> lines cut]`.
- When it holds no text, and the output has a line that does, drop the blank lines after the last such line, count them as cut, and keep whole lines from that line up in the same way. When that keeps the line, return the result under `[<cut> lines cut]`.
- When the line still does not fit, take the length of `[<all lines> lines cut, and the start of one]\n` from the share instead. Keep as many characters from the end of the line's text as are left once its line ending, if it has one, is counted. Return them, with the ending, under `[<whole lines cut> lines cut, and the start of one]`. The count is of whole lines, both before the line and after it, so it is 0 for a single long line.
- When no character of the line's text is left, return the note that counts all the lines cut, alone. Test for this before slicing: `text[-0:]` is the whole string.
- An output that is only whitespace is cut as now.

In `tests/domain/test_build.py`, change `test_one_line_longer_than_its_room_is_cut_whole` to expect the end of the line under the new note. Add tests of `fitted` for: a long line after short ones; a line shorter than its share but longer than the room the note leaves; a long line followed by blank lines; a short line followed by more blank lines than fit (`ok` and 200 blank lines in a share of 100 gives `[200 lines cut]` and `ok`); a short line followed by blank lines where some are cut from the top and the rest fit; several outputs sharing the room; and a share too small for a character of the line. Each asserts that the result is no longer than its share.

### Step 2: Count the newline added after an output
- delivers: R4

In `_comment` in `src/asdlc/cli.py`, take `len(outputs)` from `room` as well. `_fenced` in `src/asdlc/presentation/pull.py` adds a newline after an output that does not end with one, and the measurement with every output empty does not count it.

In `tests/test_task_stop.py`, add a test whose check, set with `checks_on_main`, prints one line longer than `build.ROOM` with no final newline. It asserts that the comment holds the end of the line and `and the start of one`, that the comment is no longer than `build.ROOM`, and that it does not hold `the middle of this comment is cut`.

## Risks

- Step 1 is the riskiest. A wrong count of what is left can give more than the share, or, through `text[-0:]`, the whole line. The tests assert the length of each result.
- C1: a comment whose other parts leave a share too small for the note still shows none of that output, and `held` can still cut the middle of a comment that is too long, including when a long run of backticks in a kept part of a line lengthens its fence. The spec records that limit as accepted on 2026-12-25 by an agent in the owner's place, and this plan does not guarantee a check a minimum share.

## Proof

- R1: the tests in `tests/domain/test_build.py` for a long line alone, after short ones, followed by blank lines, and shorter than its share but longer than the room the note leaves, each ending with the end of the line.
- R2: the same tests assert `and the start of one` with the count of whole lines, and the tests where the line is shown whole assert the note without it.
- R3: the tests for a short line followed by blank lines, both where they all fit and where they do not, show the line whole.
- R4: the new test in `tests/test_task_stop.py`, and the tests in `tests/domain/test_build.py` of several outputs sharing the room and of each result's length.
- `just check` passes.
