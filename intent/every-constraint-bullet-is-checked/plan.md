---
kind: plan
---
# Plan: Constraints written with '*', '+' or as a numbered list are never checked against the spec

## Files that change

- src/asdlc/domain/documents.py
- src/asdlc/domain/lint.py
- tests/domain/test_documents.py
- tests/domain/test_lint.py

## Order of work

### Step 1: Lint reads a constraint written with any list marker
- delivers: R1, R2, R3, R4, R5, R6

In `src/asdlc/domain/documents.py`, add `constraint_items(lines: Sequence[str]) -> tuple[str, ...]` beside `bullets`. It takes a section's lines, as `sections` gives them, and returns each list item's text without its marker:

- A line that starts `- ` is an item wherever it is, a code fence included, as `bullets` reads it today.
- A line that starts `* ` or `+ `, or digits followed by `.` or `)` and a space, is an item when it is outside a code fence.
- A `*` thematic break, such as `* * *`, is not an item: a line of three or more `*` with only white space between or after them.
- An indented line joins the item above it, as in `bullets`.

For the fence, track an opening and closing marker with `_FENCE`, as `unread_replaces` does: a fence is closed only by the marker that opened it. If a shared function that says which lines are inside a fence is on `main` by then (the `other-code-fences-hide-examples` spec designs one), use it instead of a second reading.

In `src/asdlc/domain/lint.py`, read the intent's `CONSTRAINTS` section with `constraint_items` instead of `bullets`, still through `filled`. `_plain`, the table reading and the finding's message stay as they are. `lint.py` no longer imports `bullets`. `bullets` itself is unchanged in `documents.py`, where `## Files that change` still uses it, as does `src/asdlc/cli.py`.

Tests:

- `tests/domain/test_documents.py`: each marker is read and stripped (`* `, `+ `, `1. `, `2) `); a wrapped item is one line; `* * *` is not an item; a `* ` or numbered line inside a backtick or `~~~` fence is not an item, and a `- ` line inside one still is.
- `tests/domain/test_lint.py`, beside `test_a_spec_says_how_each_constraint_in_its_intent_is_met`: for each new marker, a constraint with no row gives `constraints`, with and without the `How each constraint in the intent is met` section, and a row holding the text without the marker satisfies it; `* * *` under `## Constraints` gives no finding; a `<placeholder>` item with a new marker gives none.

Finish with `just check`.

## Risks

- The one step is also the riskiest part: lint can now report a finding on documents that passed before. The spec's C1 records the decision that an intent mixing `-` with other markers has every item read, so such a spec may need a row it did not need before.
- A line of prose or a wrapped line that is not indented and starts with a number and `. ` or `) ` (a year ending a sentence, for example) is read as a numbered item under R3. The finding quotes it, and indenting the line joins it to the item above.
- Only items that start a line are read, as the spec's design says, so an indented `*`, `+` or numbered line is joined to the item above, or ignored when there is none.
- The `other-code-fences-hide-examples` spec changes how a fence is read in the same file. It does not ask for a change to `bullets`, but whichever is built second should use one reading of a fence.

## Proof

- R1, R2, R3: the new cases in `tests/domain/test_lint.py` for `*`, `+`, `1. ` and `2) `, each giving `constraints` with no row and no section.
- R4: the cases in `tests/domain/test_lint.py` where the row holds the text without the marker and the findings are empty.
- R5: `test_a_spec_says_how_each_constraint_in_its_intent_is_met`, `test_a_constraint_is_a_list_item_that_someone_filled_in` and `test_list_items_are_read_whole_and_a_placeholder_is_not_an_entry` pass unedited, and a new case in `tests/domain/test_documents.py` shows that a `- ` intent with a fenced `* ` example yields only its `- ` items.
- R6: the `* * *` cases in `tests/domain/test_documents.py` and `tests/domain/test_lint.py`.
- All: `just check` exits 0.
