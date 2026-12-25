---
kind: spec
---
# Spec: Changes merged per week divides by the span between the first and last merge, not the period asked about

## Requirements

### R1: With `--since`, changes merged per week is the number of merges listed divided by the weeks in the period that starts at that date

The period starts at 00:00 UTC on the date given, not at the first merge listed. The merges listed are those `asdlc measure show merged-per-week` prints for the same date. The period ends when the command is run (C2), and is never taken as less than one week (C3).

### R2: With `--since`, moving the date earlier over a time with no merges gives a lower number of changes merged per week

This holds for the same merges listed, once the period is longer than one week. The two runs are compared as if made at the same time.

### R3: Without `--since`, changes merged per week is worked out as it is today

It is the number of merges divided by the weeks from the first to the last of them, never less than one week.

## Design

`src/asdlc/domain/measures.py` works the value out. Today `_worked` divides the number of merges by the time from the first to the last of them, taken as at least one week, and `since` only drops the changes before the date.

- `Measure` gains the start and the end of the period, as plain times. The start is empty when no date was given.
- `since(measure, when)` sets the start to `when`, as well as dropping earlier changes.
- `measures` is given the end of the period, the time the command is run, as data. The domain reads no clock.
- For `How.PER_WEEK` alone, `_worked` divides the number of changes by the time from the start to the end, never less than one week, when there is a start. With no start it works the value out as today (R3). Every other way of working a value out is left as it is.

`src/asdlc/cli.py` supplies the end to `measures`. `_limited` already turns the date into 00:00 UTC.

`src/asdlc/presentation/text.py` and `data.py` print the value they are handed and do not change. `asdlc measure show` lists the same merges as before.

`tests/domain/test_measures.py` gains the cases for R1 and R2, on plain data. Its `test_merged_per_week_and_a_new_authors_first_merge`, which gives no date, goes on expecting what it expects (R3). `README.md`, under "Measures and evals", says what the number is divided by.

With `--since` and no merge since that date, the line still says `no change since then` and prints no number, as now. The intent asks for no change there.

The start without `--since`, the end and the shortest period are decided under C1, C2 and C3.

## How each constraint in the intent is met

The intent states no constraint.

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: When no `--since` is given, when does the period start?
- answer: carried

The intent, the code and the request do not say what is wanted. Carried to C1, where it is decided: at the first merge, with the value left as it is today.

### Q2: When does the period end?
- answer: carried

The intent, the code and the request do not say what is wanted. Carried to C2, where it is decided: when the command is run.

### Q3: What is the shortest period a weekly number is worked out over?
- answer: carried

The code uses one week today, which the intent describes as part of the behaviour and still asks about. Carried to C3, where it is decided: one week.

## Areas of concern

### C1: Where the period starts without `--since` is not decided
- owner: Bruk Habtu

Proposed: at the first merge, as now, since no other period was asked about. It would then end where C2 says, so quiet time after the last merge would lower the number without `--since` too. The other choice is to leave the value without `--since` exactly as it is today.

**Decided 2026-12-25 by an agent in the owner's place:** leave the value without `--since` exactly as it is today (R3).

Reason: the intent's outcome speaks of `--since` alone, so this is the smallest change that meets it. Where the proposal above says the value would end as C2 says, it does not.

Not taken: ending the period without `--since` at the time the command is run, which would change a number nobody asked to change.

### C2: Where the period ends is not decided
- owner: Bruk Habtu

Proposed: the time the command is run, so that quiet time after the last merge counts. The value of the same merges then falls from one day to the next. The other choice is the latest commit on `main` as last fetched, which holds still but does not count the quiet time since that commit, and can be earlier than a merge GitHub already lists. R1 and R2 cannot be built until this is decided.

**Decided 2026-12-25 by an agent in the owner's place:** the period ends when the command is run.

Reason: it is what counts the quiet time the intent is about, up to now, which is what `--since` asks for.

Not taken: the latest commit on `main` as last fetched, which leaves out the quiet time after that commit.

### C3: The shortest period is not decided
- owner: Bruk Habtu

Proposed: one week, as the code has it. With it, ten merges and a `--since` date less than a week before the end still read as 10 a week. A shorter minimum turns a burst into a large weekly number.

**Decided 2026-12-25 by an agent in the owner's place:** one week.

Reason: it is what the code uses today, and a weekly number over less than a week says more than was seen.

Not taken: a shorter minimum, which turns a burst into a large weekly number.
