---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5, R6]
size: 3
---
# Task: Lint reads a constraint written with any list marker

## What to build

Step 1 of the plan. `asdlc document check` compares an intent's constraints with the spec's table only for lines that start `- `, so a constraint written with `*`, `+` or a number is skipped without a finding.

In `src/asdlc/domain/documents.py`, add `constraint_items(lines: Sequence[str]) -> tuple[str, ...]` beside `bullets`. It takes a section's lines, as `sections` gives them, and returns each list item's text without its marker:

- A line that starts `- ` is an item wherever it is, a code fence included, as `bullets` reads it today.
- A line that starts `* ` or `+ `, or digits followed by `.` or `)` and a space, is an item when it is outside a code fence.
- A `*` thematic break, such as `* * *`, is not an item: a line of three or more `*` with only white space between or after them.
- Only a line that starts with its marker is an item. An indented line joins the item above it, as in `bullets`.

For the fence, track the opening and closing marker with `_FENCE`, as `unread_replaces` does: a fence is closed only by the marker that opened it. If a shared function that says which lines are inside a fence is on `main` by then (the `other-code-fences-hide-examples` spec designs one), use it instead of a second reading.

In `src/asdlc/domain/lint.py`, `check` reads the intent's `CONSTRAINTS` section with `constraint_items` instead of `bullets`, still through `filled`. `_plain`, the table reading and the finding's message stay as they are. `lint.py` no longer imports `bullets`. `bullets` itself does not change: `parse` in `documents.py` and `src/asdlc/cli.py` use it for `## Files that change`.

An intent that mixes `-` with other markers has every item read, as the spec's C1 records, so its spec may get a finding it did not get before.

Tests:

- `tests/domain/test_documents.py`: `* `, `+ `, `1. ` and `2) ` are each read and stripped; a wrapped item is one line; `* * *` is not an item; a `* ` or numbered line inside a backtick or `~~~` fence is not an item, and a `- ` line inside one still is; a `- ` section with a fenced `* ` example yields only its `- ` items.
- `tests/domain/test_lint.py`, beside `test_a_spec_says_how_each_constraint_in_its_intent_is_met`: for each new marker, a constraint with no row gives `constraints`, with and without the `How each constraint in the intent is met` section, and a row holding the text without the marker satisfies it; `* * *` under `## Constraints` gives no finding; a `<placeholder>` item with a new marker gives none.

## Done when

- A constraint written with `*`, `+`, `1. ` or `2) ` and no row in the spec gives a `constraints` finding, with and without the `How each constraint in the intent is met` section.
- A row holding the constraint's text without its marker leaves no finding, for each of those markers.
- A `* * *` line under `## Constraints` gives no finding.
- `test_a_spec_says_how_each_constraint_in_its_intent_is_met`, `test_a_constraint_is_a_list_item_that_someone_filled_in` and `test_list_items_are_read_whole_and_a_placeholder_is_not_an_entry` pass unedited.
- `bullets` is unchanged.
- The tests listed above are there.
- `just check` exits 0.
