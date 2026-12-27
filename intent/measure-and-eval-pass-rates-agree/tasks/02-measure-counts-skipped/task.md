---
kind: task
step: 2
delivers: [R1, R2, R3, R4]
depends: [01-count-every-asked-run]
size: 2
---
# Task: Make measure count the runs a suite did not record

## What to build

Step 2 of the plan, on top of `counted` in `src/asdlc/domain/evals.py`, which the task this depends on adds.

In `_measures` in `src/asdlc/cli.py`, build `evaluated` from `evals.counted(_recorded(root))` in place of `_recorded(root)`. The `Change` made from each run stays as it is. `asdlc measure list` and `asdlc measure show eval-pass-rate` both go through `_measures`, so both change. `eval_start`, `eval_show` and `src/asdlc/domain/measures.py` do not change, and nothing is added to the record. Suites already recorded are counted the new way (C3 in the spec), and so are the unreached runs of an interrupted suite (C2, R4). With more than one suite, `measure list` keeps pooling every run asked for (C1).

In `tests/test_eval_start.py`, add a test of the two commands on one record. With the `replay` fixture, `made` writes the case `a`. Also write `.asdlc/evals/b.toml` in the test, with the same `from` and a check that passes on the untouched copy, such as `true`, so that `b` is refused. Run `start_eval("--runs", "3")`: `a` passes 3 times, `b` is refused once and its other 2 runs are skipped.

In the `**Measures.**` list in `README.md`, add that `eval-pass-rate` is over every run each `eval start` in the record was asked for: a run with no line counts as not passed, and `measure show` lists it as `not recorded`.

## Done when

- `_measures` makes its eval changes from `evals.counted(_recorded(root))`.
- The new test shows that `eval show` gives `50%` and `3/6` for the suite.
- The new test shows that the `eval-pass-rate` line of `measure list` gives `50%` from 6.
- The new test shows that `measure show eval-pass-rate` prints two lines for `not recorded` at `0%`.
- The `**Measures.**` list in `README.md` says what `eval-pass-rate` counts and how `measure show` lists a run with no line.
- `eval_start`, `eval_show` and `src/asdlc/domain/measures.py` are unchanged.
- `just check` passes.
