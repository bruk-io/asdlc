---
kind: plan
---
# Plan: Someone new can start using asdlc and read its measures

## Files that change

- README.md
- src/asdlc/cli.py
- src/asdlc/domain/evals.py
- src/asdlc/domain/measures.py
- src/asdlc/io/github.py
- tests/domain/test_eval_cases.py
- tests/domain/test_measures.py
- tests/io/test_github.py
- tests/test_cli.py
- tests/test_eval_start.py

## Order of work

### Step 1: Say why the pull requests were not read
- delivers: R4, R5, R6

In `src/asdlc/io/github.py`, `closed_pulls` hands back the program's error text, a string, when it has no rows to give. In `src/asdlc/domain/measures.py`, add a function that takes whether there is an `origin` and that text and gives the note, and let `measures` be told the note to use when it has no pull requests. A check run that cannot be read still says `GitHub did not answer`. In `src/asdlc/cli.py`, `_closed` gives the note in place of None, and `_measures` passes it on.

### Step 2: Work the eval pass rate out over each case's latest suite
- delivers: R7, R8, R9

In `src/asdlc/domain/evals.py`, add `current` beside `counted`: of the runs `counted` gives, each case's from the latest suite that holds a line of it, and the unrecorded ones of those suites. In `src/asdlc/domain/measures.py`, a `Measure` can hold every run to show beyond those behind its value, and `since` filters both. In `src/asdlc/cli.py`, `_measures` passes both and `measure show` prints every run. Rewrite the README's `eval-pass-rate` bullet.

### Step 3: Write the quickstart
- delivers: R1, R2, R3

Add `## Quickstart` to `README.md` above `## The chain`, with what has to be in place, the steps to a first merge and `asdlc measure list`, and the measures that then have a value.

## Risks

- Step 2 changes a value people may have read. C1 and C2 of the spec say what is accepted.
- The note of step 1 for a remote gh does not know rests on gh's wording (C3).
- Step 3 is the riskiest: nothing keeps the quickstart working (C4).

## Proof

- R1: reading the quickstart's list of what has to be in place.
- R2: one walk through by a person in a new repository (C4). The commands that need neither GitHub nor a session are run in a throwaway repository, and the pull request says which were not.
- R3: a test in `tests/domain/test_measures.py` that one merged intent gives the named measures a value.
- R4: tests of the note in `tests/domain/test_measures.py`, and of `measure list` with no `origin` in `tests/test_cli.py`.
- R5: tests of the note with gh's error text, and in `tests/io/test_github.py` that the text is handed back.
- R6: tests of the note with any other error text.
- R7: tests of `current` in `tests/domain/test_eval_cases.py`, and of the commands on one record of two suites in `tests/test_eval_start.py`.
- R8: tests of `current` with a suite that was asked for runs it has no line for.
- R9: a test of `since` in `tests/domain/test_measures.py`, and of `measure show eval-pass-rate` in `tests/test_eval_start.py`.
