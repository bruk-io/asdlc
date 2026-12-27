---
kind: plan
---
# Plan: Changes merged per week divides by the span between the first and last merge, not the period asked about

## Files that change

- src/asdlc/domain/measures.py
- src/asdlc/cli.py
- tests/domain/test_measures.py
- tests/test_cli.py
- README.md

## Order of work

### Step 1: Work changes merged per week out over the period that starts at `--since`
- delivers: R1, R2, R3

The spec's areas of concern C1, C2 and C3 each carry a decision, and this step builds them: without `--since` the value stays as it is, the period ends when the command is run, and it is never taken as less than one week.

In `src/asdlc/domain/measures.py`:

- `Measure` gains `start: int | None = None` and `end: int = 0`, both Unix seconds. `start` is None when no date was given.
- `since(measure, when)` sets `start` to `when` in the `replace` that drops earlier changes. A measure that is already missing is still returned unchanged.
- `measures` gains `end: int = 0`, the time the command is run, and puts it on each measure it returns, for example with `replace` over what `one` gives. The domain reads no clock. Say what `end` is in the docstring.
- `Measure.value` and `Measure.parts` hand `_worked` what it needs of the period. In `_worked`, `How.PER_WEEK` with a start divides the number of changes by `max((end - start) / _WEEK, 1)`. With no start it divides as it does today, by the span from the first change to the last. With no change it gives 0, as today. Every other `How` is left as it is.

In `src/asdlc/cli.py`, `_measures` passes `end=int(time.time())` to `measures`. `time` is already imported. `_limited` already turns the date into 00:00 UTC and does not change. Both `measure list` and `measure show` go through these two functions.

In `tests/domain/test_measures.py`, on plain data, with `end` handed to `measures` and `since` applied to `merged-per-week`:

- the number of changes kept, divided by the weeks from the date to the end, where the first merge kept is later than the date and the last is before the end (R1);
- a date less than a week before the end gives the number of changes kept (R1);
- an earlier date with the same changes kept and the same end gives a lower value, the period being longer than a week (R2);
- `test_merged_per_week_and_a_new_authors_first_merge` gives no date and goes on passing unchanged (R3). Add that the value without a date is the same whatever `end` is.

In `tests/test_cli.py`, one test that the command supplies the end: with the `gh` stand-in `_github_with_check_runs(remote, total=1, given=1)`, whose one pull request merged on 2026-01-01, `measure list --since 2025-01-01` gives a `merged-per-week` value below 1. Today it gives 1.

In `README.md`, under "Measures and evals", add a line to the list of how to read the values: with `--since`, changes merged per week is the merges since that day over the weeks from its start, in UTC, until the command is run; without it, over the weeks from the first merge to the last; either way never less than one week.

## Risks

- The same `--since` gives a lower value from one day to the next when nothing merges. This is what C2 decided, and the README line says where the period ends.
- `measures` defaults `end` to 0, so a caller that uses `since` and leaves `end` out gets a period taken as one week, with no error. `_measures` in `cli.py` is the one caller outside the tests, and the test in `tests/test_cli.py` covers it.
- A `--since` date later than the newest merge still prints no number, only `no change since then`, as the spec's design says.
- Other work open against the same files can conflict: pull request #340 changes `src/asdlc/domain/measures.py` and `tests/domain/test_measures.py`, and #342 changes `src/asdlc/cli.py`, `tests/test_cli.py` and `README.md`. Whichever merges second merges `main` into its branch.

## Proof

- R1: the two R1 cases in `tests/domain/test_measures.py`, and the test in `tests/test_cli.py` for the end the command supplies.
- R2: the earlier-date case in `tests/domain/test_measures.py`.
- R3: `test_merged_per_week_and_a_new_authors_first_merge` in `tests/domain/test_measures.py`, with the check that `end` does not change the value without a date.
- All of them: `just check` exits 0.
