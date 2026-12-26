---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5, R6, R7]
size: 2
---
# Task: Report a title or a value that is still a template's placeholder

## What to build

The plan's step 1, the only one: `asdlc document check` reports a title or a value that is still a template's placeholder.

In `src/asdlc/domain/documents.py`, add a pattern beside the other patterns: the whole of the text, spaces around it aside, is one `<`, then text with no `<` or `>` in it, then one `>`. Do not use or change `filled`, which would also drop `<slug> and <task>`.

In `parse`, once the frontmatter and the items are read, add a finding under a new rule, `placeholder`, for each of these that matches the pattern:

- the document's title, as `title(body)` gives it;
- the title of each item that `items` returns;
- each property value in an item's `props`;
- each frontmatter value in `meta`, and each entry of a value that is a list.

The finding's path is the document's. Its message quotes the placeholder and says where it is: the title, the item by `label(item)` and its property when it is one, or the frontmatter key. The findings `parse` and `lint` already give for the same text stay as they are. Nothing in `asdlc requirement list` changes. A placeholder left in the text of a body is not reported: that is out of this intent (C1 in the spec).

In `tests/domain/test_documents.py`, test on plain text. In `tests/test_templates.py`, test that `parse` reports the placeholders of every template from `files.template`, so that a template reworded out of this shape fails a test.

## Done when

- A test in `tests/domain/test_documents.py` shows that `# Spec: <the intent's title>` gives a `placeholder` finding.
- A test shows that a requirement, a question, an area of concern and a step titled with a placeholder each give one.
- A test shows that `- owner: <who decides>` gives one.
- A test shows that `author: <who asked for this>` and `depends: [<another task's folder name>]` each give one.
- A test shows that `intent/<slug>` and `<slug> and <task>` give none, and that a cited heading inside a fence of three backticks is not judged.
- The tests of reported placeholders compare the finding's path and check that its message holds the placeholder.
- A test in `tests/test_templates.py` shows that `parse` reports the title and value placeholders of each template.
- `filled` and `asdlc requirement list` are unchanged.
- `uv run asdlc document check` and `uv run asdlc document check --root examples/claims` each print nothing and exit 0.
- `just check` passes.
