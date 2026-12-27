---
kind: task
step: 1
delivers: [R1, R2]
size: 2
---
# Task: Read a line of inline triple backticks as no fence

## What to build

Step 1 of `intent/fence-does-not-hide-headings/plan.md`. In `src/asdlc/domain/documents.py`, change `fences(lines, *, indented=False)` so that it passes over a line whose run is of backticks and has another backtick later on the same line, as in "```just check``` exits 0.".

- Such a line opens no fence and closes none. It counts as an ordinary line, so it is among the fenced lines only when it falls inside a fence another line opened.
- This holds with and without `indented`. A `~~~` line is read as it is today.
- A closing line with other text after its run, and no further backtick, still closes a fence. Do not change that.
- An indented run stays no fence for headings (the spec's C1). Do not change that.
- Say the rule in the docstring of `fences`.

Nothing that calls `fences` changes: `items`, `sections`, `title`, `constraint_items`, `unread_replaces` and `parse` all take the new reading from it. For `constraint_items` and `unread_replaces`, which pass `indented=True`, this means a line after an indented inline run is no longer taken as inside a fence.

Add tests on plain text in `tests/domain/test_documents.py`, and one in `tests/domain/test_lint.py` beside `test_a_constraint_after_a_long_fence_needs_a_row`.

## Done when

- A test shows that `fences` gives no fenced line and no open run for an inline run at the start of a line, and for one after spaces with `indented=True`.
- A test shows that a three-backtick fence holding an inline run is still open at that line and closes at the real closing line.
- A test shows that `parse` on a spec with an inline run before `### R2` and `### R3` gives all three requirements.
- A test shows that `parse` on a fence that holds "```x``` y" and then `### R9: e` gives no `R9`.
- A test in `tests/domain/test_lint.py` shows that an intent with an inline run before `## Constraints`, and a spec with no row for its constraint, gives the `constraints` finding.
- The docstring of `fences` states the rule for inline runs.
- `just check` passes.
