---
kind: plan
---
# Plan: Check runs with the same name from different workflows are merged, hiding a failure

## Files that change

- src/asdlc/io/github.py
- src/asdlc/domain/measures.py
- tests/io/test_github.py
- tests/domain/test_measures.py
- tests/test_cli.py

## Order of work

### Step 1: Keep a check's first run for each name in each check suite
- delivers: R1, R2

This is one step because the row that `io` hands to `domain` gains a field: changing one side alone breaks `first-pass-ci`.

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

Run `just check`.

## Risks

- A check run that gives no suite id leaves `first-pass-ci` with no number, shown as GitHub not answering, rather than a number worked out from runs that cannot be told apart. This includes a test stand-in that was not given a suite.
- The value of `first-pass-ci` can go down for a repository whose checks share a name across workflows. A repository that triggers one workflow on both push and pull request now has each of the two runs counted (C1, decided in the spec), as does a new event that starts the same workflow again on the same commit.
- Two checks of one name in one check suite, such as two jobs of one workflow, are still read as one check and its re-run (C2, a limit accepted in the spec). The work does not try to tell them apart.
- There is one step, so it is the riskiest: the order of the row's fields has to agree between `io` and `domain`, and their tests build rows separately. The tests in `tests/test_cli.py` are the ones that run both together.

## Proof

- R1: the new case in `tests/domain/test_measures.py` with two runs named `check` in different suites, one failing, gives a value of 0 whichever started first. The tests in `tests/io/test_github.py` show that each row carries its own run's suite.
- R2: in `tests/domain/test_measures.py`, a failed run and its passing re-run in one suite give 0, and a passing run and its failing re-run give 1.
- `just check` exits 0.
