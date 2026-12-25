---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 2
---
# Task: Read a constraint's fences with fences

## What to build

Step 1 of `intent/constraints-read-fences-as-others-do/plan.md`. `constraint_items` in `src/asdlc/domain/documents.py` tracks code fences itself with `_FENCE`, which matches only three backticks or `~~~` and ignores the length of a run. Change it to ask `fences(lines, indented=True)`, in the same file, which lines are in a fence, and remove `_FENCE`, which nothing else uses. The signature of `fences` stays as it is.

- A `*`, `+` or numbered line is an item only when its index is not in a fence. A thematic break made of `*` stays no item (`_STAR_BREAK`).
- A `- ` line is read wherever it is, and an indented line is joined to the item above it, both as today. The spec's C1 decides this, and `every-constraint-bullet-is-checked.R5` stays in force.
- When a fence is left open, its opening line and every line after it are read as outside a fence (R3). `fences` returns the fenced indices and the opening run, but not where that fence opens. One way to find it: start at the last line's index and step back while `fences(lines[:start], indented=True)[1]` is not None; `lines[start]` is then the opening. A fence closed earlier in the section still hides its lines.
- Update the docstring of `constraint_items` to say how a fence is read, including one left open.
- An indented run can still close a fence opened at the start of a line (the spec's C2). Do not change that here: it is left to the intent `fence-does-not-hide-headings`.

In `tests/domain/test_documents.py`, add cases on `constraint_items` beside `test_only_a_dash_line_is_a_constraint_inside_a_code_fence`, which stays as it is. In `tests/domain/test_lint.py`, add a case like `test_a_constraint_with_any_list_marker_needs_a_row`.

## Done when

- A `*`, `+` and numbered line inside a four-backtick fence and a four-`~` fence, both between two shorter runs and after a single one, is not read by `constraint_items`, and a test shows it.
- After a four-backtick fence that holds a single three-backtick line, a constraint with each of the markers `-`, `*`, `+` and numbered is read, and a test shows it.
- After an opening that is never closed, a `*`, `+` and numbered line is read, with tests that include an indented four-backtick opening followed only by a three-backtick line, and an unclosed fence after a closed one, where the closed one still hides its lines.
- A test in `tests/domain/test_lint.py` shows that an intent whose constraints hold a four-backtick fence with a single three-backtick line, then a constraint after the fence, gives the finding `constraints` when the spec has no row for it.
- `_FENCE` is gone from `src/asdlc/domain/documents.py`.
- `just check` passes.
