---
kind: spec
---
# Spec: A check whose last output line exceeds its share of the comment shows no output at all

## Requirements

### R1: When a cut output's last line with text does not fit its share together with the note, the comment shows the end of that line

An output is cut when it is longer than its share of the comment. The note is the line that says how many lines were cut, and the room it leaves is the share less its length. So this covers a line that is shorter than the share but longer than that room. It holds whether or not blank lines follow the line. It needs a share with room for the note of R2 and at least one character of the line. C1 is about a comment that leaves less than that.

### R2: The comment says when the output it shows starts partway through a line

It says so only then. It still says how many whole lines were cut, as `building-a-task.R13` asks.

### R3: When a cut output's last line with text fits its share together with the note, that line is shown whole and the output is cut only between lines

The blank lines after that line are kept when they fit with it and the note, as before. When they do not all fit, they are cut, and the line is still shown.

### R4: Outputs that are cut stay within the room left for them, when each share has room for the note

The room is what the rest of the comment leaves of the limit `task stop` holds a comment to. It counts the newline the comment adds after an output that does not end with one, so that fitted outputs do not put the comment over the limit.

## Design

The change is to `_cut` in `src/asdlc/domain/build.py`, which cuts one output to its share, and to the room `_comment` in `src/asdlc/cli.py` hands to `fitted`. `fitted`, which shares the room out, and `held`, which holds the whole comment to `ROOM`, stay as they are, and so does the wording in `src/asdlc/presentation/pull.py`.

`_cut` takes the note's longest form from the share and keeps whole lines from the end while they fit, as it does now. When what it kept holds text, that is the result, as now. When it holds none, `_cut` drops the blank lines after the last line with text, counts them as cut, and keeps whole lines from that line up in the same way. So `ok` followed by 200 blank lines, in a share of 100, becomes `[200 lines cut]` and `ok`.

Dropping those blank lines is the one cut not made from the top. They hold nothing a check said, so `building-a-task.R13`, which cuts output from the top, is read as still met.

Only when that last line with text still does not fit is it cut partway. The note then says both things, for example `[3 lines cut, and the start of one]`. `_cut` takes this longer note, at its longest, from the share, and keeps as many characters from the line's end as are left. That is always less than the whole line, so the note is true. When none are left for a character of the line, the output is the note that counts the lines cut, alone, as now. This has to be tested for, because slicing the last zero characters off a string in Python gives the whole string.

Keeping the end of the line follows what is already decided: `building-a-task.R13` cuts output from the top. It stays in force, and no requirement is replaced.

An output that holds only whitespace has no text to show and is cut as before.

`_fenced` in `src/asdlc/presentation/pull.py` adds a newline after an output that does not end with one. `_comment` measures the rest of the comment with every output empty, which does not count that newline. So it also takes one character from the room for each output.

In `tests/domain/test_build.py`, `test_one_line_longer_than_its_room_is_cut_whole` states the behaviour this spec ends. It is changed to expect the end of the line and the new note. Tests are added there for a long line after short ones, a line shorter than the share but longer than the room the note leaves, a long line followed by blank lines, a short line followed by more blank lines than fit, several outputs sharing the room, and a share too small for the note. In `tests/test_task_stop.py`, a test is added where a check prints one line longer than the limit with no final newline. It asserts that the whole comment is no longer than `ROOM` and that its middle is not cut.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The comment still fits the room it has. | R4. The note is taken from the share before any of the line is kept, the room counts the newline added after an output, and `held` still holds the whole comment to `ROOM`. |

## Open questions from intent

## Areas of concern

### C1: The rest of a comment can leave a check's output no room, so it shows none of it
- owner: asdlc-loop

The intent asks that a check that printed something shows part of its output, and that the comment still fits its room. The outputs get only what the rest of the comment leaves. Enough check lines, changed files or commit messages can leave a share smaller than the note, and `held` cuts the middle of a comment that is still too long, which can remove a check's output whole. A long run of backticks in a kept part of a line also lengthens the fence around it, which can set `held` off. Both cannot be promised in every case, because some comments have no room for every output.

This spec covers only the cause the intent reports, a long last line. The proposal is to accept that limit. Guaranteeing each check a minimum share would mean deciding what else in the comment gives way, which is more than the intent asks.

Decided 2026-12-25 by an agent in the owner's place: accept the limit. R1 and R4 hold wherever a share has room for the note, and the guard's marks, commit messages and faults in the comment keep their room. Not taken: a guaranteed minimum share for each check, which would cut some of those to make it.
