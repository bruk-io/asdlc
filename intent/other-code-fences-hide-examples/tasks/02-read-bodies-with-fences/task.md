---
kind: task
step: 2
delivers: [R1, R2, R3, R4, R5, R6]
depends: [01-report-unclosed-fence]
size: 3
---
# Task: Read headings, sections, titles and replaces lines through the one reading of a fence

## What to build

Step 2 of the plan, delivering R1 to R6. It uses `fences(lines, *, indented=False)`, which the task `01-report-unclosed-fence` adds to `src/asdlc/domain/documents.py`. In that file, replace each of the four readings of a fence with it:

- `items` skips the lines in a fence, in place of toggling on a line that starts with three backticks.
- `sections` finds no `## ` heading on a line in a fence, and still keeps the fence's lines in the section they fall in.
- `title` skips the lines in a fence. It does not look at fences today.
- `unread_replaces` calls it with `indented=True` and skips the lines in a fence, so it still sees an indented fence.

Remove the `_FENCE` pattern if nothing uses it any more. `requirements` in `src/asdlc/domain/requirements.py` needs no change, as it reads the items `parse` gives it. `src/asdlc/domain/policies.py` has its own reading for the policy list's table and is left as it is. Indented fences, inline triple backticks and unclosed three-backtick fences are left to the intent `fence-does-not-hide-headings`.

This changes what every document's headings, sections and title are read from. A three-backtick fence is now closed by a longer run of backticks too, and a three-backtick line no longer opens or closes anything inside a `~~~` or longer fence.

## Done when

- `items`, `sections`, `title` and `unread_replaces` all read fences through `fences`.
- A test in `tests/domain/test_documents.py` shows `parse` on a spec with `### R1: example` and `## Design` inside a `~~~` fence gives no finding, no item from the fence and no `Design` section (R1).
- A test in `tests/domain/test_requirements.py` shows `requirements`, on documents read from text with a heading inside a `~~~` fence, lists only the requirements outside it (R2).
- A test in `tests/domain/test_documents.py` has a four-backtick fence around a three-backtick block, with `R`, `Q`, `C` and nearly-a-heading lines, a `## ` line and a `# ` line both inside the block and after it closes, and none is read (R3).
- A test in `tests/domain/test_requirements.py` does as for R2 with a four-backtick fence around a three-backtick block (R4).
- A test in `tests/domain/test_documents.py` shows headings inside a three-backtick fence are not read, and a `# ` line in one above the real title is not the title (R5).
- A test in `tests/domain/test_documents.py` shows that after a closed fence of each of the three forms, a cited heading, a `## ` section and the title are read (R6).
- The tests already in `tests/domain/test_documents.py` for fences, sections and unread `replaces` lines are unchanged and pass.
- `uv run asdlc document check` passes on the repository.
- `just check` passes.
