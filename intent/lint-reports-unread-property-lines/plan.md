---
kind: plan
---
# Plan: A misplaced or mistyped replaces line is silently ignored

## Files that change

- src/asdlc/domain/documents.py
- tests/domain/test_documents.py

## Order of work

### Step 1: Report a replaces line that was not read
- delivers: R1, R2, R3, R4, R5, R6, R7, R8

One step, because the check and its tests are a single small change. In `src/asdlc/domain/documents.py`:

- Have `items` also give back the indices, in `body.split("\n")`, of the lines it read as a heading's properties, including a repeated one. `parse` is its only caller.
- Add a pure function that takes the body and those indices and returns the unread `replaces` lines. A line counts when it is outside a code fence, was not read as a property, and is a list item (`-`, `*` or `+`, at any indentation) beginning with `replaces` and a colon, in any case, with or without space before or after the colon, whose value begins with a requirement id (`R<n>` or `<intent>.R<n>`, in either case, in backticks or not).
- The function tracks its own fences, as the spec's design and C4 say: a fence is opened by a line whose first non-blank characters are three backticks or `~~~`, and closed only by the next such line with the same marker. `items` and `sections` keep reading fences as they do now.
- In `parse`, for a spec only, add one finding under the `property` rule for each such line. The message quotes the line and says to write `- replaces: <intent>.R<n>` directly under the requirement's heading.

`requirements` in `src/asdlc/domain/requirements.py` does not change: a reported line is still not accepted.

In `tests/domain/test_documents.py`, add the unit tests on plain text listed under Proof.

## Risks

- A false report would fail `asdlc document check` on a document that is fine. The pattern needs both a list marker and a requirement id, so a list item such as `- Replaces: the old script` is left alone. There is a test for that line.
- The new check reads fences differently from `items` and `sections` (C4). Under an indented or `~~~` fence, `items` still reads a heading at the start of a line, and the property under it, as real. This work does not change that. It belongs to `fence-does-not-hide-headings` and `other-code-fences-hide-examples`, and whichever of those is built second should use one reading for both.
- An unclosed fence hides a mistyped line after it (C4). That is left to `fence-does-not-hide-headings`.
- A misspelt key such as `- replace:`, or a line with no list marker, stays silent (C3). Other properties are not covered (C1).
- A spec on another branch with such a line will fail the check once this is merged. That is the intended effect (C2).

## Proof

All tests are in `tests/domain/test_documents.py` and go through `documents.parse`.

- R1: `- replaces:a.R1` under a requirement's heading gives one `property` finding that names the spec and quotes the line.
- R2: the same for `- Replaces: a.R1`.
- R3: the same for `* replaces: a.R1`.
- R4: the same for `- replaces: a.R1` after a detail paragraph.
- R5: the same for `- replaces: a.R1` in a Design section, under no requirement heading.
- R6: `- replaces: a.R1` directly under its heading, alone and beside another property line, adds no finding about an unread line, and the item's `replaces` is `a.R1`.
- R7: each of the shapes of R1 to R5 inside a backtick fence, an indented fence and a `~~~` fence gives no finding, and no item has `replaces`. One more case puts a `~~~` line inside a backtick fence and checks that a mistyped line after the block is still reported.
- The ordinary item `- Replaces: the old script` gives no finding, for the Requirements section's opening condition.
- R8: `uv run asdlc document check` at the repository's root and `uv run asdlc document check --root examples/claims` both print nothing.
- `just check` passes.
