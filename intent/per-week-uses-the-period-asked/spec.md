---
kind: spec
---
# Spec: Changes merged per week divides by the span between the first and last merge, not the period asked about

## Requirements

### R1: With `--since`, changes merged per week is the number of merges listed divided by the weeks in the period that starts at that date

The period starts at 00:00 UTC on the date given, not at the first merge listed. The merges listed are those `asdlc measure show merged-per-week` prints for the same date. Where the period ends is C2, and the shortest period divided by is C3.

### R2: With `--since`, moving the date earlier over a time with no merges gives a lower number of changes merged per week

This holds for the same merges listed, once the period is longer than the shortest period of C3.

## Design

`src/asdlc/domain/measures.py` works the value out. Today `_worked` divides the number of merges by the time from the first to the last of them, taken as at least one week, and `since` only drops the changes before the date.

- `Measure` gains the start and the end of the period, as plain times. The start is empty when no date was given.
- `since(measure, when)` sets the start to `when`, as well as dropping earlier changes.
- `measures` is given the end of the period as data. The domain reads no clock.
- For `How.PER_WEEK` alone, `_worked` divides the number of changes by the time from the start to the end, never less than the shortest period. Every other way of working a value out is left as it is.

`src/asdlc/cli.py` supplies the end to `measures`. `_limited` already turns the date into 00:00 UTC.

`src/asdlc/presentation/text.py` and `data.py` print the value they are handed and do not change. `asdlc measure show` lists the same merges as before.

`tests/domain/test_measures.py` gains the cases for R1 and R2, on plain data. Its `test_merged_per_week_and_a_new_authors_first_merge` is given an end. `README.md`, under "Measures and evals", says what the number is divided by.

With `--since` and no merge since that date, the line still says `no change since then` and prints no number, as now. The intent asks for no change there.

The design takes the start without `--since`, the end and the shortest period as open: C1, C2 and C3 have a proposal for each, and none is decided here.

## How each constraint in the intent is met

The intent states no constraint.

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: When no `--since` is given, when does the period start?
- answer: carried

The intent, the code and the request do not say what is wanted. Carried to C1.

### Q2: When does the period end?
- answer: carried

The intent, the code and the request do not say what is wanted. Carried to C2.

### Q3: What is the shortest period a weekly number is worked out over?
- answer: carried

The code uses one week today, which the intent describes as part of the behaviour and still asks about. Carried to C3.

## Areas of concern

### C1: Where the period starts without `--since` is not decided
- owner: Bruk Habtu

Proposed: at the first merge, as now, since no other period was asked about. It would then end where C2 says, so quiet time after the last merge would lower the number without `--since` too. The other choice is to leave the value without `--since` exactly as it is today.

### C2: Where the period ends is not decided
- owner: Bruk Habtu

Proposed: the time the command is run, so that quiet time after the last merge counts. The value of the same merges then falls from one day to the next. The other choice is the latest commit on `main` as last fetched, which holds still but does not count the quiet time since that commit, and can be earlier than a merge GitHub already lists. R1 and R2 cannot be built until this is decided.

### C3: The shortest period is not decided
- owner: Bruk Habtu

Proposed: one week, as the code has it. With it, ten merges and a `--since` date less than a week before the end still read as 10 a week. A shorter minimum turns a burst into a large weekly number.
