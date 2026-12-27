---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Carry each commit's parent ids from the timeline

## What to build

Step 1 of `intent/first-pass-ci-tied-commits/plan.md`. It is groundwork for Step 2, which needs each commit's parent ids to choose between commits that share a committer second. It changes no measure.

- `src/asdlc/io/github.py`: `_timeline` adds a sixth value to each `EventRow`, the ids of the commit's parents as a tuple of strings, read with `_field(parent, "sha")` from the row's `parents`. It is an empty tuple where the row has no list of parents. The fifth value, which says whether the commit is a merge, stays as it is. Update `EventRow` and the comment above it to match.
- `src/asdlc/domain/measures.py`: `Event` gains `parents: tuple[str, ...] = ()` after `merge`, and its docstring says so. `src/asdlc/cli.py` builds each `Event` as `Event(*row)`, so the order of the fields has to match the row, and `cli.py` needs no change.
- `tests/io/test_github.py`: give the commit in `TIMELINE` a parent with an id (it has `"parents": [{}]` today), and expect that id in the rows of `test_a_timeline_gives_each_dated_event_with_who_and_the_commit`, with an empty tuple on the events that are not commits.

## Done when

- Each timeline row ends with a tuple of the commit's parent ids, empty where the row has no list of parents.
- `Event` has `parents` after `merge`, with an empty tuple as its default.
- The timeline test in `tests/io/test_github.py` expects the parent id on the commit and an empty tuple on the other events.
- `just check` passes.
