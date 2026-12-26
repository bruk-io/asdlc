---
kind: plan
---
# Plan: measure list's eval pass rate disagrees with eval show when runs were skipped after a refusal

## Files that change

- src/asdlc/domain/evals.py
- src/asdlc/cli.py
- tests/domain/test_eval_cases.py
- tests/test_eval_start.py
- README.md

## Order of work

### Step 1: Give every run a suite was asked for, recorded or not

This is groundwork for step 2, which makes `measure` count what it gives.

In `src/asdlc/domain/evals.py`, add `counted(held: Sequence[Run]) -> tuple[Run, ...]` beside `suites`. It groups the runs by `Run.suite`, as `suites` does, oldest suite first. For each suite it gives the suite's recorded runs in their order, then one `Run` for each run asked for that has no line: `asked` less the number of lines, and none when that is not above zero. `asked` is read from the suite's first line, as `suites` reads it.

Each added `Run` has the suite's `suite` and `asked`, the `at` of the suite's last line, `not recorded` as its case, `not run` as its verdict, a cost of 0, and an empty `why`, `model` and `plugin`. It is never written to the record.

It does not look at why a line is missing. A run skipped after a refusal, a run an interrupted `eval start` did not reach and a run a suite still under way has not made are all counted alike, as `eval show` counts them. A suite with no line at all gives nothing.

`suites`, `recorded` and `runs` stay as they are.

Test it in `tests/domain/test_eval_cases.py`, where `suites` is tested, on plain `Run` values:

- a suite of 6 asked, with 3 lines `passed` and 1 `refused`, gives 6 runs, 3 of them passed, the last 2 `not recorded` with the time of the suite's last line;
- the same count for a suite with lines missing and no `refused` line, as an interrupted one has;
- a suite with all its lines gets nothing added;
- two suites are each filled in by their own `asked`;
- for one suite, the share of passed runs equals `suites(held)[0].rate`;
- no lines give no runs.

### Step 2: Make `measure` count those runs
- delivers: R1, R2, R3, R4

In `_measures` in `src/asdlc/cli.py`, build `evaluated` from `evals.counted(_recorded(root))` in place of `_recorded(root)`. The `Change` made from each run stays as it is. `measure list` and `measure show eval-pass-rate` both go through `_measures`, so both change. `eval_start` and `eval_show` do not change, and neither does `src/asdlc/domain/measures.py`.

In `tests/test_eval_start.py`, add a test of the two commands on one record. With the `replay` fixture, `made` writes the case `a`. Also write `.asdlc/evals/b.toml` in the test, with the same `from` and a check that passes on the untouched copy, such as `true`, so that `b` is refused. Run `start_eval("--runs", "3")`: `a` passes 3 times, `b` is refused once and its other 2 runs are skipped. Check that `eval show` gives `50%` and `3/6`, that the `eval-pass-rate` line of `measure list` gives `50%` from 6, and that `measure show eval-pass-rate` prints two lines for `not recorded` at `0%`.

In the `**Measures.**` list in `README.md`, add that `eval-pass-rate` is over every run each `eval start` in the record was asked for: a run with no line counts as not passed, and `measure show` lists it as `not recorded`.

## Risks

- Step 2 is the riskier step, though both are small: it changes a value that people may have read. As C3 decides, suites already recorded are counted the new way, so their rate can read lower and never higher.
- C1: with more than one suite, the one figure pools every run asked for and need not match any row of `eval show`. The test of step 2 holds one suite.
- C2: a suite stopped by hand lowers `eval-pass-rate` although the agent did nothing wrong. A suite still running reads low until it ends.
- The count `measure list` prints beside the value now includes runs that were never made.
- The docstring of `measures` in `src/asdlc/domain/measures.py` says `evaluated` is one change for each eval run recorded. That is no longer exact, and the spec's design leaves the file unchanged.
- `intent/interrupted-eval-run-recorded/plan.md` also changes `src/asdlc/cli.py` and `tests/test_eval_start.py`, in `eval_start` and `_replay`. The line it records for an interrupted run is one line more, so `counted` adds one run less for that suite and the count stays right.

## Proof

- R1: the tests of `counted` in `tests/domain/test_eval_cases.py`, and the test of step 2 in `tests/test_eval_start.py`, where `measure list` gives `50%` from 6.
- R2: the test of step 2: `eval show` and `measure list` both give `50%` for the one suite.
- R3: the test of step 2: `measure show eval-pass-rate` prints two `not recorded` lines at `0%`.
- R4: the test of `counted` in `tests/domain/test_eval_cases.py` for a suite with lines missing and no `refused` line, whose share equals the rate `suites` gives. `measure list` and `measure show` take the same runs from `counted` for it as for a refused suite.
