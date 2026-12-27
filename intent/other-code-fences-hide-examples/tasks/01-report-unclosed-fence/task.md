---
kind: task
step: 1
delivers: [R7]
size: 3
---
# Task: Read fences in one function and report a long or tilde fence that is never closed

## What to build

Step 1 of the plan, delivering R7. In `src/asdlc/domain/documents.py`, add a function `fences(lines, *, indented=False)` that says which lines of a body are inside a code fence and whether the last fence is still open. It returns the indices of the lines in a fence, opening and closing lines included, and the opening run of a fence left open, or None.

- A fence opens with a run of three or more backticks, or three or more `~`, and closes with a line that starts with a run of the same character at least as long.
- Text after the run is ignored on both lines.
- A run is read at the start of a line only, unless `indented` is true, when spaces before it are allowed.

In `parse`, for every kind of document, call it on `body.split("\n")` without `indented`. When the run left open starts with `~`, or is four or more backticks, add one finding with the rule `fence` that says which run was never closed. An unclosed run of three backticks adds nothing: that case is left to the intent `fence-does-not-hide-headings`.

Do not change `items`, `sections`, `title` or `unread_replaces`. The next task does that. This one comes first so that no version on `main` reads these fences without reporting one left open.

## Done when

- `fences` is in `src/asdlc/domain/documents.py` with the signature and results above.
- Tests on plain text in `tests/domain/test_documents.py` cover what `fences` returns for each form of fence, for a shorter run and for the other character inside a fence, and for a fence left open.
- Tests there show `parse` gives the `fence` finding for an unclosed `~~~` fence and an unclosed four-backtick fence, and none for a closed one or for an unclosed three-backtick one.
- `uv run asdlc document check` on a repository whose spec has an unclosed `~~~` fence prints the `fence` finding and exits 1.
- `items`, `sections`, `title` and `unread_replaces` are unchanged.
- `just check` passes.
