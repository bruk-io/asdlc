---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 3
---
# Task: Lint reports requirements that replace each other in a cycle

## What to build

Step 1 of `intent/lint-finds-replaces-cycles/plan.md`, the whole step. The requirements are in `spec.md` beside it.

In `src/asdlc/domain/lint.py`, add a private pure function beside `_plain` that takes what `lint` already has in `known` (full id to requirement, each with `replaces`, the full id of what it replaces or None) and returns the cycles. The module already has `_cycles`, which groups the tasks that wait on each other: give the new function a name of its own, such as `_replacement_cycles`, and leave `_cycles` as it is. A requirement replaces at most one other, so this walk is simpler than that grouping.

From each requirement, follow `replaces` until it is None, names an id that is not in `known`, or reaches a requirement already passed. It is a cycle only when the walk comes back to a requirement on the current path; the cycle is the part of the path from there on, so a requirement that only leads into a cycle is not in it. Keep a set of requirements already walked, so that each cycle is returned once, and use a loop and not recursion, so that a long cycle cannot hit the recursion limit. Order the ids in a cycle, and the cycles, the same way on every run.

In `lint`, call it after the loop over `replacers` and, for each cycle, add a finding with `wrong(..., "replaces", ...)` on the `spec.md` (from `specs`) of each intent that has a requirement in the cycle, once for each such spec. A cycle of one gets its own wording, that the requirement replaces itself. A longer one says that the requirements replace each other in a cycle and lists their full ids, and no others. `about` needs no change, since it picks findings by path.

Do not change `src/asdlc/domain/requirements.py`: what is read as in force stays as it is, so requirements in a cycle still read as replaced (the spec's C1). The guard does not change either.

In `tests/domain/test_lint.py`, add unit tests on plain data, using `library` and `about` as the tests there do. The file already has a `cycle` helper for task cycles, so name any new helper differently. Cover:

- a requirement that replaces itself, written bare and in full;
- a cycle of two in one spec;
- a longer cycle across specs, with the finding on each spec once and `about` returning it for each of those slugs;
- two separate cycles, each reported once and naming only its own requirements;
- a requirement outside a cycle that replaces one inside it, which the cycle finding does not name (the existing finding that the target is replaced twice still appears);
- a chain of three or more with no cycle, which gives no finding;
- a very long cycle.

## Done when

- A requirement that replaces itself, written bare or in full, gives a `replaces` finding that says it replaces itself, and `about` returns it for the intent's slug.
- A cycle of two or more, in one spec or across several, gives a `replaces` finding once on the spec of each intent in it, naming the requirements in the cycle and no other.
- A requirement that only leads into a cycle is not named by the cycle finding.
- A chain with no cycle gets no finding about a cycle.
- In a scratch copy of `examples/claims`, `uv run asdlc document check --root <copy>` exits 1, bare and with the slug, for a requirement that replaces itself and for two that replace each other.
- The tests listed above are in `tests/domain/test_lint.py`.
- `just check` passes, and `uv run asdlc document check` at the root prints nothing.
- `src/asdlc/domain/requirements.py` is unchanged.
