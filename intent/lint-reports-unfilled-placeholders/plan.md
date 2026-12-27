---
kind: plan
---
# Plan: Unfilled template placeholders pass lint and become requirements in force

## Files that change

- src/asdlc/domain/documents.py
- tests/domain/test_documents.py
- tests/test_templates.py

## Order of work

### Step 1: Report a title or a value that is still a template's placeholder
- delivers: R1, R2, R3, R4, R5, R6, R7

In `src/asdlc/domain/documents.py`, add a pattern for a placeholder beside the other patterns: the whole of the text, spaces around it aside, is one `<`, then text with no `<` or `>` in it, then one `>`. Do not use or change `filled`, which also drops `<slug> and <task>`.

In `parse`, once the frontmatter and the items are read, add a finding under a new rule, `placeholder`, for each of these that matches the pattern:

- the document's title, as `title(body)` gives it;
- the title of each item that `items` returns;
- each property value in an item's `props`;
- each frontmatter value in `meta`, and each entry of a value that is a list.

The finding's path is the document's. Its message quotes the placeholder and says where it is: the title, the item by `label(item)` and its property when it is one, or the frontmatter key. The findings `parse` and `lint` already give for the same text stay as they are. Nothing in `asdlc requirement list` changes.

In `tests/domain/test_documents.py`, test on plain text: a title, an item title of each mark, a property value, a plain frontmatter value and a list entry that are placeholders are each reported with the placeholder in the message; `intent/<slug>` and `<slug> and <task>` are not; and a cited heading inside a fence of three backticks is not. In `tests/test_templates.py`, test that `parse` reports the placeholders of every template from `files.template`, so that a template reworded out of this shape fails a test.

## Risks

- There is one step, and its risk is reporting something that is meant. A title or value that is wholly something else in angle brackets, such as `<br>`, is reported too; the spec's design accepts this.
- A document fresh from a `new` command still has placeholders in its headings and properties, so `asdlc document check` and the lint hook report them until they are replaced. The hook reports on the whole intent, so while one new task is being written it can name the placeholders of another.
- A repository that uses the plugin, or a branch not yet merged, may hold a placeholder that passes today and will be a finding after this change.
- C1: a placeholder left in the text of a body still passes lint. This plan does not report it.

## Proof

- R1: a test in `tests/domain/test_documents.py` where `# Spec: <the intent's title>` gives a `placeholder` finding.
- R2: a test in the same file where a requirement, a question, an area of concern and a step titled with a placeholder each give one.
- R3: a test in the same file where `- owner: <who decides>` gives one.
- R4: a test in the same file where `author: <who asked for this>` and `depends: [<another task's folder name>]` each give one.
- R5: a test in the same file where `intent/<slug>` and `<slug> and <task>` give none.
- R6: the tests for R1 to R4 compare the finding's path and check that its message holds the placeholder.
- R7: `uv run asdlc document check` and `uv run asdlc document check --root examples/claims` each print nothing and exit 0.
