---
kind: task
step: 1
delivers: [R1, R3, R4]
size: 2
---
# Task: Let an entry of may_change cover the path it spells

## What to build

Step 1 of the plan in `intent/eval-bracket-paths-match/plan.md`. A case's `may_change` path with square brackets, such as `app/[id]/page.tsx`, does not match its own file, because `[id]` is read as one character out of `i` and `d`.

In `src/asdlc/domain/evals.py`, change `outside` so that a file also counts as covered when its path is equal to an entry of `may_change`. Keep the `fnmatchcase` match and the folder prefix (an entry ending in `/`) as they are, so a bracketed entry goes on being read as a set of characters too: C1 of the spec decided that. Change the docstring of `outside` to say that an entry covers a file by spelling it, matching it or being a folder above it. `asdlc eval start` in `src/asdlc/cli.py` already calls `outside` and needs no change.

In `tests/domain/test_eval_cases.py`, beside `test_a_change_is_outside_unless_a_pattern_or_a_folder_covers_it`, add tests on plain data for the entry `app/[id]/page.tsx`.

## Done when

- `outside(["app/[id]/page.tsx"], ["app/[id]/page.tsx"])` is empty, and a test checks it.
- `app/i/page.tsx` and `app/d/page.tsx` are still not outside the entry `app/[id]/page.tsx`, and a test checks it.
- `app/x/page.tsx` is outside the entry `app/[id]/page.tsx`, and a test checks it.
- `test_a_change_is_outside_unless_a_pattern_or_a_folder_covers_it` passes unchanged.
- The docstring of `outside` names all three ways an entry covers a file.
- `just check` exits 0.
