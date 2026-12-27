---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Give every run a suite was asked for, recorded or not

## What to build

Step 1 of the plan. It is groundwork for step 2, which makes `asdlc measure` count what this gives. Nothing calls the new function until then.

In `src/asdlc/domain/evals.py`, add `counted(held: Sequence[Run]) -> tuple[Run, ...]` beside `suites`. It groups the runs by `Run.suite`, as `suites` does, oldest suite first. For each suite it gives the suite's recorded runs in their order, then one `Run` for each run asked for that has no line: `asked` less the number of lines, and none when that is not above zero. `asked` is read from the suite's first line, as `suites` reads it.

Each added `Run` has the suite's `suite` and `asked`, the `at` of the suite's last line, `not recorded` as its case, `not run` as its verdict, a cost of 0, and an empty `why`, `model` and `plugin`. It is never written to the record.

It does not look at why a line is missing. A run skipped after a refusal, a run an interrupted `eval start` did not reach and a run a suite still under way has not made are all counted alike, as `asdlc eval show` counts them. A suite with no line at all gives nothing.

`suites`, `recorded` and `runs` stay as they are.

Test it in `tests/domain/test_eval_cases.py`, where `suites` is tested, on plain `Run` values (`run_of` there makes one).

## Done when

- A test gives `counted` a suite of 6 asked, with 3 lines `passed` and 1 `refused`, and gets 6 runs, 3 of them passed, the last 2 `not recorded` with the time of the suite's last line.
- A test shows the same count for a suite with lines missing and no `refused` line, as an interrupted one has.
- A test shows that a suite with all its lines gets nothing added.
- A test shows that two suites are each filled in by their own `asked`.
- A test shows that for one suite the share of passed runs equals `suites(held)[0].rate`.
- A test shows that no lines give no runs.
- `suites`, `recorded` and `runs` are unchanged.
- `just check` passes.
