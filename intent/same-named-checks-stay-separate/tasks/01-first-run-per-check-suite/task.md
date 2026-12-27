---
kind: task
step: 1
delivers: [R1, R2]
size: 3
---
# Task: Keep a check's first run for each name in each check suite

## What to build

Step 1 of `intent/same-named-checks-stay-separate/plan.md`, all of it. `first-pass-ci` keeps only the earliest check run of each name, so two different checks that share a name read as a check and its re-run, and a failure in one is hidden. Keep the earliest run of each name in each check suite. The source and test changes go together, because the row that `io` hands to `domain` gains a field.

In `src/asdlc/io/github.py`:

- `_check_runs` hands back `(name, conclusion, started, suite)` for each run, where `suite` is the integer at `check_suite.id`. `_field` gives text only, so it cannot read this value.
- When any run of a commit has no integer there, `_check_runs` returns None for that commit, as `_listed_runs` does for a run with no integer `id`.
- The return types of `_check_runs` and `check_runs`, and the docstring of `check_runs`, say the new shape. The request, with `filter=all`, stays as it is.

In `src/asdlc/domain/measures.py`:

- `Checks` becomes a tuple of `(name, conclusion, started, suite)` with an integer suite, and the comment above it says so.
- `_first_ci` keys its `first` dictionary on `(suite, name)`. Which conclusions are in `_PASSED`, and the rule that a commit counts only when every first run has a conclusion, stay as they are.

`src/asdlc/cli.py` passes the rows from `github.check_runs` to `measures` and does not change.

In `tests/domain/test_measures.py`, every check run the file builds gains a suite, both those given to `asked` and the one given to `measures` directly. `test_first_pass_ci_judges_the_commit_that_was_ready_by_each_checks_first_run` keeps its case of a failure and then a passing re-run in one suite. Add:

- two runs named `check` in different suites, one passing and one failing: the value is 0, with the failing one started first and with it started second;
- two runs named `check` in one suite, the earlier passing and the later failing: the value is 1.

In `tests/io/test_github.py`, the runs in `CHECKS` and those `checks_page` builds gain `check_suite`, and the expected rows, including what `passed` gives, gain the suite. Add a test that a run with no `check_suite.id`, or one that is not an integer, gives None for its commit. In the printed answers of `test_a_later_page_that_is_not_check_runs_is_no_answer`, keep each case failing for the reason it already tests.

In `tests/test_cli.py`, the runs `_github_with_check_runs` builds gain `check_suite`.

The spec decides two things that this task does not reopen: the two runs a push and a pull request start count as two checks (C1), and two checks of one name in one check suite are still read as one (C2).

## Done when

- With two runs named `check` on the judged commit in different suites, one passing and one failing, `first-pass-ci` is 0, whichever started first, and a test in `tests/domain/test_measures.py` shows it.
- In one suite, a failed run and its passing re-run give 0, a passing run and its failing re-run give 1, and tests in `tests/domain/test_measures.py` show both.
- Each row `github.check_runs` gives carries its own run's suite, and tests in `tests/io/test_github.py` show it.
- A commit with a run that has no integer `check_suite.id` gives None, and a test in `tests/io/test_github.py` shows it.
- `just check` exits 0.
