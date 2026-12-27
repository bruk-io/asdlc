---
kind: plan
---
# Plan: First-pass CI picks the parent when two commits share a committer second

## Files that change

- src/asdlc/io/github.py
- src/asdlc/domain/measures.py
- tests/io/test_github.py
- tests/domain/test_measures.py

## Order of work

### Step 1: Carry each commit's parent ids from the timeline

Groundwork for Step 2, which needs the parent ids to choose between tied commits. It changes no measure.

- `src/asdlc/io/github.py`: `_timeline` adds a sixth value to each `EventRow`, the ids of the commit's parents as a tuple of strings, read with `_field(parent, "sha")` from the row's `parents`. It is an empty tuple where the row has no list of parents. The fifth value, which says whether the commit is a merge, stays as it is. Update the comment above `EventRow` to match.
- `src/asdlc/domain/measures.py`: `Event` gains `parents: tuple[str, ...] = ()` after `merge`, and its docstring says so. `src/asdlc/cli.py` builds each `Event` as `Event(*row)`, so the order of the fields has to match the row, and `cli.py` needs no change.
- `tests/io/test_github.py`: give the commit in `TIMELINE` a parent with an id (it has `"parents": [{}]` today), and expect that id in the rows of `test_a_timeline_gives_each_dated_event_with_who_and_the_commit`, with an empty tuple on the events that are not commits.

### Step 2: Judge the tied commit the others do not build on
- delivers: R1, R2, R3, R4

In `first_ready_commit` in `src/asdlc/domain/measures.py`, keep the filter as it is: `committed` events dated no later than the first ready time, merges included. Return an empty string when none is left, as today. Then, in place of `max`:

1. Take the commits that hold the latest time among those, in the order the timeline lists them.
2. Find every ancestor of each of them by following `parents` from id to id through all the `committed` events on the pull request's timeline, so that a line passing through an earlier commit is still followed. A parent id that is not on the timeline ends that line.
3. Drop each tied commit that is an ancestor of another tied commit.
4. Return the id of the last one left, in timeline order (C1 in the spec).

In `tests/domain/test_measures.py`, let the `made` helper take parent ids, and add tests of `first_ready_commit` for:

- two commits with one time, the second a child of the first, listed in both orders: the child each time (R1)
- two tied commits joined only through a commit with an earlier time, the descendant listed first: the descendant (R1)
- two tied commits with no line of parents between them: the last one listed (C1)
- commits with different times, where the one with the latest time is not the last listed: the latest (R2)
- a child of the tied head dated after the ready time: not judged (R3)

The existing `test_first_pass_ci_judges_the_commit_that_was_ready_by_each_checks_first_run` stays unchanged and passes. Run `just check`.

## Risks

- Step 2 is the riskiest: a walk that follows parents only among the tied commits would miss a line that runs through an earlier commit. The second test above covers it.
- The walk relies on GitHub's timeline giving each parent its `sha`. The spec read this for pull request #114. If an id is missing, no line is found and the last one listed is judged; the check for R4 against GitHub shows whether the ids are read.
- C1: where neither tied commit builds on the other, timeline order chooses. The spec records that this has not been tried against GitHub.
- C2: a commit dated before the ready time and pushed after it is still judged. This plan does not change that.

## Proof

- R1: the tests of a parent and child with one time, and of the line through an earlier commit, in `tests/domain/test_measures.py`.
- R2: the test of commits with different times in the same file.
- R3: the test of a child dated after the ready time in the same file.
- R4: `uv run asdlc measure show first-pass-ci` in this repository, with `gh` able to reach GitHub, prints a line for #114. It reads GitHub, so it is run by hand and is not part of `just check`.
