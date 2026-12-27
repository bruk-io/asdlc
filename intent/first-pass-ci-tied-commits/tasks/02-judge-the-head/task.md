---
kind: task
step: 2
delivers: [R1, R2, R3, R4]
depends: [01-carry-parent-ids]
size: 3
---
# Task: Judge the tied commit the others do not build on

## What to build

Step 2 of `intent/first-pass-ci-tied-commits/plan.md`. Where several of a build's commits share the latest committer second, first-pass CI judges the one the others do not build on, in place of the first one the timeline lists. It needs `Event.parents`, which the task `01-carry-parent-ids` adds.

In `first_ready_commit` in `src/asdlc/domain/measures.py`, keep the filter as it is: `committed` events dated no later than the first ready time, merges included. Return an empty string when none is left, as today. Then, in place of `max`:

1. Take the commits that hold the latest time among those, in the order the timeline lists them.
2. Find every ancestor of each of them by following `parents` from id to id through all the `committed` events on the pull request's timeline, so that a line passing through an earlier commit is still followed. A parent id that is not on the timeline ends that line.
3. Drop each tied commit that is an ancestor of another tied commit.
4. Return the id of the last one left, in timeline order (C1 in `spec.md`).

In `tests/domain/test_measures.py`, let the `made` helper take parent ids, and add tests of `first_ready_commit` for:

- two commits with one time, the second a child of the first, listed in both orders: the child each time (R1)
- two tied commits joined only through a commit with an earlier time, the descendant listed first: the descendant (R1)
- two tied commits with no line of parents between them: the last one listed (C1)
- commits with different times, where the one with the latest time is not the last listed: the latest (R2)
- a child of the tied head dated after the ready time: not judged (R3)

For R4, run `uv run asdlc measure show first-pass-ci` in this repository with `gh` able to reach GitHub. It is run by hand and is not part of `just check`.

## Done when

- Of commits sharing the latest time, `first_ready_commit` returns one that is not an ancestor of another of them, in either timeline order, including a line through an earlier commit.
- Where neither tied commit builds on the other, it returns the last one listed.
- Where one commit alone holds the latest time, it returns that commit, and a commit dated after the ready time is never returned.
- The five tests above are in `tests/domain/test_measures.py`.
- `test_first_pass_ci_judges_the_commit_that_was_ready_by_each_checks_first_run` is unchanged and passes.
- `uv run asdlc measure show first-pass-ci` prints a line for #114, and the pull request that builds this task shows that line.
- `just check` passes.
