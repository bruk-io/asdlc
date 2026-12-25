---
kind: spec
---
# Spec: A check whose last output line exceeds its share of the comment shows no output at all

## Requirements

### R1: When the last line with text a check printed is longer than its share of the comment, the comment shows the end of that line

This holds whether or not blank lines follow it. It needs a share with room for the note of R2 and at least one character of the line. C1 is about a comment that leaves less than that.

### R2: The comment says when the output it shows starts partway through a line

It still says how many whole lines were cut, as `building-a-task.R13` asks.

### R3: An output whose last line with text fits its share is cut only between lines, as before

### R4: Outputs that are cut stay within the room left for them, when each share has room for the note

The room is what the rest of the comment leaves of the limit `task stop` holds a comment to.

## Design

The change is to `_cut` in `src/asdlc/domain/build.py`, which cuts one output to its share. `fitted`, which shares the room out, and `held`, which holds the whole comment to `ROOM`, stay as they are, and so does the wording in `src/asdlc/presentation/pull.py`.

`_cut` keeps whole lines from the end while they fit, as it does now. When what it kept holds no text, it takes the last line that has text and keeps as many characters from that line's end as the share holds after the note. The blank lines after that line are dropped and counted as cut. The note then says both things, for example `[3 lines cut, and the start of one]`. The note's longest form is taken from the share before anything is kept. When that leaves no room for a character of the line, the output is the note alone, as now. This has to be tested for, because slicing the last zero characters off a string in Python gives the whole string.

Keeping the end of the line follows what is already decided: `building-a-task.R13` cuts output from the top. It stays in force, and no requirement is replaced.

An output that holds only whitespace has no text to show and is cut as before.

In `tests/domain/test_build.py`, `test_one_line_longer_than_its_room_is_cut_whole` states the behaviour this spec ends. It is changed to expect the end of the line and the new note. Tests are added for a long line after short ones, a long line followed by blank lines, several outputs sharing the room, and a share too small for the note.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The comment still fits the room it has. | R4. The note is taken from the share before any of the line is kept, and `held` still holds the whole comment to `ROOM`. |

## Open questions from intent

## Areas of concern

### C1: The rest of a comment can leave a check's output no room, so it shows none of it
- owner: asdlc-loop

The intent asks that a check that printed something shows part of its output, and that the comment still fits its room. The outputs get only what the rest of the comment leaves. Enough check lines, changed files or commit messages can leave a share smaller than the note, and `held` cuts the middle of a comment that is still too long, which can remove a check's output whole. A long run of backticks in a kept part of a line also lengthens the fence around it, which can set `held` off. Both cannot be promised in every case, because some comments have no room for every output.

This spec covers only the cause the intent reports, a long last line. The proposal is to accept that limit. Guaranteeing each check a minimum share would mean deciding what else in the comment gives way, which is more than the intent asks.
