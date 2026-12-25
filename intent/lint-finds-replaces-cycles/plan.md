---
kind: plan
---
# Plan: A requirement that replaces itself, or two that replace each other, passes lint

## Files that change

- src/asdlc/domain/lint.py
- tests/domain/test_lint.py

## Order of work

### Step 1: Report a cycle of replacements from lint
- delivers: R1, R2, R3

In `src/asdlc/domain/lint.py`, add a private pure function beside `_plain` that takes what `lint` already has in `known` (full id to requirement, each with `replaces`, the full id of what it replaces or None) and returns the cycles. From each requirement, follow `replaces` until it is None, names an id that is not in `known`, or reaches a requirement already passed. It is a cycle only when the walk comes back to a requirement on the current path; the cycle is the part of the path from there on, so a requirement that only leads into a cycle is not in it. Keep a set of requirements already walked, so that each cycle is returned once, and use a loop and not recursion, so that a long cycle cannot hit the recursion limit. Order the ids in a cycle, and the cycles, the same way on every run.

In `lint`, call it after the loop over `replacers` and, for each cycle, add a finding with `wrong(..., "replaces", ...)` on the `spec.md` (from `specs`) of each intent that has a requirement in the cycle, once for each such spec. A cycle of one gets its own wording, that the requirement replaces itself. A longer one says that the requirements replace each other in a cycle and lists their full ids, and no others. `about` needs no change, since it picks findings by path. Do not change `src/asdlc/domain/requirements.py`: what is read as in force stays as it is (C1).

In `tests/domain/test_lint.py`, add unit tests on plain data, using `library` and `about` as the tests there do:

- a requirement that replaces itself, written bare and in full;
- a cycle of two in one spec;
- a longer cycle across specs, with the finding on each spec once and `about` returning it for each of those slugs;
- two separate cycles, each reported once and naming only its own requirements;
- a requirement outside a cycle that replaces one inside it, which the cycle finding does not name (the existing finding that the target is replaced twice still appears);
- a chain of three or more with no cycle, which gives no finding;
- a very long cycle.

Then run `just check`, and `uv run asdlc document check` at the root.

## Risks

- A walk that reports the requirements leading into a cycle, or reports a cycle once for each place it was entered, would break R2. The tests for a requirement outside a cycle and for separate cycles cover this.
- The new finding could fail documents already on main. `just check` covers the worked example, and `uv run asdlc document check` at the root covers this repository's documents.
- Other work edits `src/asdlc/domain/lint.py` and `tests/domain/test_lint.py`: at the time of writing, the open pull requests #319 (cycles in task `depends`, which adds its own cycle function) and #321 (coverage skips requirements no longer in force). Start from main as it then is, and keep the two kinds of cycle apart: a requirement replaces at most one other, so this walk is simpler than grouping tasks.
- C1: requirements in a cycle still read as replaced, so `asdlc requirement list` leaves them out until the documents are corrected. The spec has this decided as report only, and the plan keeps to that.

## Proof

- R1: the tests in `tests/domain/test_lint.py` for a requirement that replaces itself, bare and in full, show a `replaces` finding that `about` returns for the intent's slug. In a scratch copy of `examples/claims` with a `- replaces:` line that names its own requirement, `uv run asdlc document check --root <copy>`, bare and with the slug, prints the finding and exits 1.
- R2: the tests in `tests/domain/test_lint.py` for a cycle of two, a longer cycle across specs, two separate cycles and a requirement that leads into a cycle show the requirements named, and no others, and the finding under each slug. In the same kind of scratch copy with two requirements that replace each other, the command exits 1, bare and with the slug.
- R3: the test in `tests/domain/test_lint.py` for a chain shows no finding, and `just check` and `uv run asdlc document check` at the root pass.
