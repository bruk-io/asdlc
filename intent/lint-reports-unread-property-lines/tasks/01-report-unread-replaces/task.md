---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5, R6, R7, R8]
size: 3
---
# Task: Report a replaces line that was not read

## What to build

Step 1 of `intent/lint-reports-unread-property-lines/plan.md`, all of it. Today `items` in `src/asdlc/domain/documents.py` reads properties only from the unbroken run of `- key: value` lines under a cited heading. A `- replaces:` line that is misplaced or mistyped is read as text, the old requirement stays in force and `asdlc document check` reports nothing. Such a line is to be reported, not accepted.

In `src/asdlc/domain/documents.py`:

- Have `items` also give back the indices, in `body.split("\n")`, of the lines it read as a heading's properties, including a repeated one. `parse` is its only caller.
- Add a pure function that takes the body and those indices and returns the unread `replaces` lines. A line counts when all of these hold:
  - it is outside a code fence;
  - it was not read as a property;
  - it is a list item (`-`, `*` or `+`, at any indentation) beginning with `replaces` and a colon, in any case, with or without space before or after the colon;
  - its value begins with a requirement id (`R<n>` or `<intent>.R<n>`, in either case, in backticks or not).
- The function tracks its own fences: a fence is opened by a line whose first non-blank characters are three backticks or `~~~`, and closed only by the next such line with the same marker. `items` and `sections` keep reading fences as they do now.
- In `parse`, for a spec only, add one finding under the `property` rule for each such line. The message quotes the line and says to write `- replaces: <intent>.R<n>` directly under the requirement's heading.

`requirements` in `src/asdlc/domain/requirements.py` does not change. A misspelt key such as `- replace:`, a line with no list marker, and the other properties stay unreported, as the spec's C1 and C3 decide. How headings are read inside fences is not changed here (C4).

In `tests/domain/test_documents.py`, add unit tests on plain text that go through `documents.parse`, one for each case under "Proof" in the plan.

## Done when

- A spec with `- replaces:a.R1` under a requirement's heading gives one `property` finding that names the spec and quotes the line (R1).
- The same holds for `- Replaces: a.R1` (R2) and `* replaces: a.R1` (R3) under the heading.
- The same holds for `- replaces: a.R1` after a detail paragraph (R4) and in a Design section under no requirement heading (R5).
- `- replaces: a.R1` directly under its heading, alone and beside another property line, adds no finding about an unread line, and the item's `replaces` is `a.R1` (R6).
- Each shape of R1 to R5 inside a backtick fence, an indented fence and a `~~~` fence gives no finding, and no item has `replaces` (R7).
- A mistyped line after a backtick fence that holds a `~~~` line is still reported.
- The list item `- Replaces: the old script` gives no finding.
- `uv run asdlc document check` at the repository's root and `uv run asdlc document check --root examples/claims` both print nothing (R8).
- `just check` passes.
