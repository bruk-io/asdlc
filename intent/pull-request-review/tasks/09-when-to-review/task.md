---
kind: task
step: 7
delivers: [R10]
depends: [07-model-and-limits]
size: 1
---
# Task: Say in CLAUDE.md when a pull request is reviewed

## What to build

This is all of step 7 of `intent/pull-request-review/plan.md` (R10 in the spec beside it).

The plan has this step wait on C3. It was decided as the spec proposes, by the agent working for the owner, in the owner's place: every pull request with code is reviewed, as an instruction in `CLAUDE.md` and not a gate, and an unresolved Important finding stops no merge.

Add that to `CLAUDE.md`: a review is run with `asdlc review start <number>` on every pull request with code; a pull request that only adds or changes documents under `intent/` needs none; nothing blocks a merge on it. Say that each review spends money, up to 2 USD. No hook, check or merge gate changes.

`CLAUDE.md` says to run `uv run asdlc eval start` before a change to it is merged, and that an agent asks the person first. Give the expected cost when asking. The paid runs of this task are at most 4 USD in all, unless the person names another limit.

## Done when

- `CLAUDE.md` says when a pull request is reviewed, which need none, and that a finding stops no merge.
- A person has read it.
- The pull request gives the pass rate of `uv run asdlc eval start`, which is a paid run, or says that it was not run. Nothing else in this intent waits on it.
- `just check` passes.
