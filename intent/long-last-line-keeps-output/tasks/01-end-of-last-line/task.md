---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 3
---
# Task: Show the end of a last line that does not fit

## What to build

Step 1 of `intent/long-last-line-keeps-output/plan.md`. Change `_cut` in `src/asdlc/domain/build.py`, which cuts one check's output to its share of the `task stop` comment. `fitted`, which shares the room out and calls it, does not change, and neither does `held`.

Today `_cut` takes the length of `[<all lines> lines cut]\n` from the share and keeps whole lines from the end while they fit, so a last line longer than what is left leaves only the note. Change it so that:

- An output no longer than its share is returned as it is.
- Otherwise split it with `splitlines(keepends=True)` and keep whole lines from the end as now. When what is kept holds text (something other than whitespace), return it under `[<cut> lines cut]`.
- When it holds no text, and the output has a line that does, drop the blank lines after the last such line, count them as cut, and keep whole lines from that line up in the same way. When that keeps the line, return the result under `[<cut> lines cut]`.
- When the line still does not fit, take the length of `[<all lines> lines cut, and the start of one]\n` from the share instead. Keep as many characters from the end of the line's text as are left once its line ending, if it has one, is counted. Return them, with the ending, under `[<whole lines cut> lines cut, and the start of one]`. The count is of whole lines, both before the line and after it, so it is 0 for a single long line.
- When no character of the line's text is left, return the note that counts all the lines cut, alone. Test for this before slicing: `text[-0:]` is the whole string.
- An output that is only whitespace is cut as now.

In `tests/domain/test_build.py`, change `test_one_line_longer_than_its_room_is_cut_whole` to expect the end of the line under the new note, and give it a name that says so. Add tests of `fitted` for:

- a long line after short ones;
- a line shorter than its share but longer than the room the note leaves;
- a long line followed by blank lines;
- a short line followed by more blank lines than fit (`ok` and 200 blank lines in a share of 100 gives `[200 lines cut]` and `ok`);
- a short line followed by blank lines where some are cut from the top and the rest fit;
- several outputs sharing the room;
- a share too small for a character of the line.

## Done when

- A last line with text that does not fit its share together with the note is shown by its end, under a note ending `and the start of one` with the count of whole lines cut, whether it stands alone, follows short lines, is followed by blank lines, or is shorter than the share but longer than the room the note leaves.
- A last line with text that fits together with the note is shown whole, under a note without `and the start of one`, both when the blank lines after it all fit and when they do not.
- A share too small for any character of the line gives only the note that counts all the lines cut.
- `tests/domain/test_build.py` has a test for each case listed above, and each asserts that the result is no longer than its share.
- `just check` passes.
