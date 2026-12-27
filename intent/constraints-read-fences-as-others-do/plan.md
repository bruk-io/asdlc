---
kind: plan
---
# Plan: Constraints read code fences the way the rest of a document does

## Files that change

- src/asdlc/domain/documents.py
- tests/domain/test_documents.py
- tests/domain/test_lint.py

## Order of work

### Step 1: Read a constraint's fences with `fences`
- delivers: R1, R2, R3

In `src/asdlc/domain/documents.py`, change `constraint_items` to ask `fences(lines, indented=True)` which lines are in a fence, in place of tracking fences with `_FENCE`. Remove `_FENCE`, which nothing else uses.

- `fences` returns the indices of the fenced lines and the opening run of a fence left open, but not where that fence opens. When a fence is left open, find its opening line and treat every line from it onwards as outside a fence (R3). One way, with the signature of `fences` unchanged: start at the last line's index and step back while `fences(lines[:start], indented=True)[1]` is not None; `lines[start]` is then the opening. A fence closed earlier in the section still hides its lines.
- A `*`, `+` or numbered line is an item only when its index is not in a fence. A thematic break made of `*` stays no item.
- A `- ` line is read wherever it is, and an indented line is joined to the item above it, both as today. The spec's C1 decides this, and `every-constraint-bullet-is-checked.R5` stays in force.
- Update the docstring to say how a fence is read, including one left open.

In `tests/domain/test_documents.py`, beside `test_only_a_dash_line_is_a_constraint_inside_a_code_fence`, which stays as it is, add cases on `constraint_items`:

- R1: a `*`, `+` and numbered line inside a four-backtick and a four-`~` fence, both between two shorter runs and after a single one, is not read.
- R2: after a four-backtick fence that holds a single three-backtick line, a constraint with each of the markers `-`, `*`, `+` and numbered is read.
- R3: after an opening that is never closed, a `*`, `+` and numbered line is read. Include an indented four-backtick opening followed only by a three-backtick line, and an unclosed fence that follows a closed one, where the closed one still hides its lines.

In `tests/domain/test_lint.py`, add a case like `test_a_constraint_with_any_list_marker_needs_a_row`: an intent whose constraints hold a four-backtick fence with a single three-backtick line, then a constraint after the fence, gives the finding `constraints` when the spec has no row for it.

## Risks

- A fence left open now hides nothing from `constraint_items`, so a `*`, `+` or numbered line after an unclosed three-backtick fence is read where it is hidden today. An intent with such a line can get a new finding. This is what R3 and the spec's C3 decide.
- Finding where the open fence starts is the part most likely to be wrong: taking every fenced line as unfenced would also show the lines of earlier closed fences. The R3 case with a closed fence before an open one covers it.
- C1: `- ` lines and indented lines inside a fence are still read. Do not change that here.
- C2: an indented run can still close a fence opened at the start of a line, so a later line of that example is read. It is left to the intent `fence-does-not-hide-headings`.

## Proof

- `constraints-read-fences-as-others-do.R1`: the R1 cases in `tests/domain/test_documents.py` pass under `uv run pytest tests/domain/test_documents.py`.
- `constraints-read-fences-as-others-do.R2`: the R2 cases in `tests/domain/test_documents.py` and the new finding case in `tests/domain/test_lint.py` pass.
- `constraints-read-fences-as-others-do.R3`: the R3 cases in `tests/domain/test_documents.py` pass.
- `just check` passes.
