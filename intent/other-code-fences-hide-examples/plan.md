---
kind: plan
---
# Plan: Example headings inside '~~~' or four-backtick fences are read as real ones and fail a valid spec

## Files that change

- src/asdlc/domain/documents.py
- tests/domain/test_documents.py
- tests/domain/test_requirements.py

## Order of work

### Step 1: Read fences in one place, and report a `~~~` or long fence that is never closed
- delivers: R7

In `src/asdlc/domain/documents.py`, add a function `fences(lines, *, indented=False)` that says which lines of a body are inside a code fence and whether the last fence is still open. It returns the indices of the lines in a fence, opening and closing lines included, and the opening run of a fence left open, or None. A fence opens with a run of three or more backticks or three or more `~`, and closes with a line that starts with a run of the same character at least as long. Text after the run is ignored on both lines. A run is read at the start of a line only, unless `indented` is true, when spaces before it are allowed.

In `parse`, for every kind of document, call it on `body.split("\n")` without `indented`. When the run left open starts with `~`, or is four or more backticks, add one finding with the rule `fence` that says which run was never closed. An unclosed run of three backticks adds nothing.

`items`, `sections`, `title` and `unread_replaces` are not changed in this step. It comes first so that no version on `main` reads these fences without reporting one left open.

Tests on plain text in `tests/domain/test_documents.py`: what `fences` returns for each form of fence, for a shorter run or the other character inside a fence, and for a fence left open; and that `parse` gives the finding for an unclosed `~~~` and four-backtick fence, and none for a closed one or an unclosed three-backtick one.

### Step 2: Use that reading wherever a body is read
- delivers: R1, R2, R3, R4, R5, R6

In `src/asdlc/domain/documents.py`, replace each of the four readings of a fence with `fences`:

- `items` skips the lines in a fence, in place of toggling on a line that starts with three backticks.
- `sections` finds no `## ` heading on a line in a fence, and still keeps the fence's lines in the section they fall in.
- `title` skips the lines in a fence. It does not look at fences today.
- `unread_replaces` calls it with `indented=True` and skips the lines in a fence, so it still sees an indented fence.

Remove the `_FENCE` pattern if nothing uses it any more. `requirements` in `src/asdlc/domain/requirements.py` needs no change, as it reads the items `parse` gives it. `src/asdlc/domain/policies.py` has its own reading for the policy list's table and is left as it is.

Tests in `tests/domain/test_documents.py` and `tests/domain/test_requirements.py`, as under Proof. The tests already in `tests/domain/test_documents.py` for fences, sections and unread `replaces` lines stay as they are and pass.

## Risks

- Step 2 is the riskiest: it changes what every document's headings, sections and title are read from. No Markdown file on `main` at 6bee230 had a line starting with `~~~` or four backticks, after any indentation, so no document there should read differently. `just check` and `uv run asdlc document check` show it.
- A three-backtick fence is now closed by a longer run of backticks too, and a three-backtick line no longer closes or opens anything inside a `~~~` or longer fence.
- A line of inline code that starts with four or more backticks opens a fence that may never close. Step 1 then reports it.
- The finding of R7 is worked out from fences at the start of a line. An indented fence that is never closed can still hide a `replaces` line from `unread_replaces`, as it can today.
- C1: `fence-does-not-hide-headings` changes the same lines of `documents.py`. The spec records the decision that its spec builds on the one reading made here, so inline triple backticks, unclosed three-backtick fences and indented fences are left to it.
- C2: an unclosed `~~~` or longer fence would hide every later heading once step 2 is built. The order of the steps puts the report first. The unclosed three-backtick fence is left to the other intent.

## Proof

- R1: a test in `tests/domain/test_documents.py` that `parse` on a spec with `### R1: example` and `## Design` inside `~~~` gives no finding, no item from the fence and no `Design` section.
- R2: a test in `tests/domain/test_requirements.py` that `requirements`, on documents read from text with a heading inside `~~~`, lists only the requirements outside the fence.
- R3: a test in `tests/domain/test_documents.py` of a four-backtick fence around a three-backtick block, with `R`, `Q`, `C` and nearly-a-heading lines, a `## ` line and a `# ` line both inside the block and after it closes. None is read.
- R4: a test in `tests/domain/test_requirements.py` as for R2, with a four-backtick fence around a three-backtick block.
- R5: a test in `tests/domain/test_documents.py` that headings inside a three-backtick fence are not read, and that a `# ` line in one above the real title is not the title.
- R6: a test in `tests/domain/test_documents.py` that, after a closed fence of each of the three forms, a cited heading, a `## ` section and the title are read.
- R7: the tests of step 1 in `tests/domain/test_documents.py`. `uv run asdlc document check` on a repository whose spec has an unclosed `~~~` fence prints the `fence` finding and exits 1.
