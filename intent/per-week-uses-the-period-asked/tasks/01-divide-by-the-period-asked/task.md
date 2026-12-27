---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 2
---

# Task: Work changes merged per week out over the period that starts at --since

## What to build

Step 1 of the plan, the whole of it. With `--since`, changes merged per week is the number of merges `asdlc measure show merged-per-week` lists for that date, divided by the weeks from 00:00 UTC on that date until the command is run, never taken as less than one week. Without `--since` the value stays as it is worked out today.

In `src/asdlc/domain/measures.py`:

- `Measure` gains `start: int | None = None` and `end: int = 0`, both Unix seconds. `start` is None when no date was given.
- `since(measure, when)` sets `start` to `when` in the `replace` that drops earlier changes. A measure that is already missing is still returned unchanged.
- `measures` gains `end: int = 0`, the time the command is run, and puts it on each measure it returns, for example with `replace` over what its inner function `one` gives. The domain reads no clock. Say what `end` is in the docstring.
- `Measure.value` and `Measure.parts` hand `_worked` what it needs of the period. In `_worked`, `How.PER_WEEK` with a start divides the number of changes by `max((end - start) / _WEEK, 1)`. With no start it divides as it does today, by the span from the first change to the last. With no change it gives 0, as today. Every other `How` is left as it is.

In `src/asdlc/cli.py`, `_measures` passes `end=int(time.time())` to `measures`. `time` is already imported. `_limited` already turns the date into 00:00 UTC and does not change. Both `measure list` and `measure show` go through these two functions.

In `tests/domain/test_measures.py`, on plain data, with `end` handed to `measures` and `since` applied to `merged-per-week`, add the cases listed under "Done when".

In `tests/test_cli.py`, add one test that the command supplies the end: with the `gh` stand-in `_github_with_check_runs(remote, total=1, given=1)`, whose one pull request merged on 2026-01-01, `measure list --since 2025-01-01` gives a `merged-per-week` value below 1. Today it gives 1.

In `README.md`, under "Measures and evals", add a line to the list of how to read the values: with `--since`, changes merged per week is the merges since that day over the weeks from its start, in UTC, until the command is run; without it, over the weeks from the first merge to the last; either way never less than one week.

A `--since` date later than the newest merge still prints no number, only `no change since then`.

Other work open against the same files can conflict: pull request #340 changes `src/asdlc/domain/measures.py` and `tests/domain/test_measures.py`, and #342 changes `src/asdlc/cli.py`, `tests/test_cli.py` and `README.md`. Whichever merges second merges `main` into its branch.

## Done when

- A test in `tests/domain/test_measures.py` shows that with a date, the value is the number of changes kept divided by the weeks from the date to the end, where the first merge kept is later than the date and the last is before the end (R1).
- A test there shows that a date less than a week before the end gives the number of changes kept (R1).
- A test there shows that an earlier date, with the same changes kept and the same end, gives a lower value once the period is longer than a week (R2).
- `test_merged_per_week_and_a_new_authors_first_merge`, which gives no date, passes unchanged, and a test shows that without a date the value is the same whatever `end` is (R3).
- A test in `tests/test_cli.py` shows that `measure list --since 2025-01-01` gives a `merged-per-week` value below 1.
- `README.md` says under "Measures and evals" what the number is divided by, with and without `--since`.
- `just check` exits 0.
