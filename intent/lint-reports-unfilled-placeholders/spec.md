---
kind: spec
---
# Spec: Unfilled template placeholders pass lint and become requirements in force

## Requirements

### R1: `asdlc document check` reports a document whose title is still a template's placeholder

The title is the document's first heading without its kind, such as `<the intent's title>` in `# Spec: <the intent's title>`.

### R2: `asdlc document check` reports an item title that is still a template's placeholder

This covers the title of every cited heading: a requirement, a question, an area of concern and a plan's step.

### R3: `asdlc document check` reports an item's property value that is still a template's placeholder

A property is a `- key: value` line under a cited heading, such as `- owner: <who decides>`.

### R4: `asdlc document check` reports a frontmatter value that is still a template's placeholder

This covers a plain value, such as `author: <who asked for this>`, and each entry of a list, such as `depends: [<another task's folder name>]`.

### R5: A title or value with angle brackets as only part of its text is not reported

`intent/<slug>` is not reported, and neither is `<slug> and <task>`, which starts and ends with a bracket.

### R6: Each such finding names the document and the placeholder

### R7: The documents on `main` and in the worked example get no finding about a placeholder

## Design

A title or value is a placeholder when the whole of it, spaces around it aside, is one `<`, then text with no `<` or `>` in it, then one `>`. Every placeholder that the templates in `src/asdlc/templates/` put in a title or a value has this shape. The rule reads the shape, not the templates' wording, so a placeholder that was reworded and left in its brackets is still reported. The cost is that a title or value that is wholly something else in angle brackets, such as `<br>` or `<https://example.com>`, is reported too.

The existing `filled` in `src/asdlc/domain/documents.py` is not used for this: it drops any entry that starts with `<` and ends with `>`, which would report `<slug> and <task>`. What `filled` does for constraints, files, policies and a closing's reason stays as it is.

The rule goes in `parse` in `src/asdlc/domain/documents.py`, since it needs one document only. `parse` already holds the title, the items with their properties, and the frontmatter. A cited heading inside a fence opened by three backticks is not read as an item today, so it is not judged. Tests go in `tests/domain/test_documents.py`.

The intent's "property value" is read here as including frontmatter values (R4), although the code calls those keys. The templates put placeholders there too.

The `new` commands write frontmatter from the values they are given, not from the template's, so R4 is about frontmatter typed or edited by hand. A document fresh from a `new` command still holds placeholders in its body and headings, so `asdlc document check` reports those in headings and properties until they are replaced.

A placeholder can already draw another finding, such as `step` or `depends` in a task. Those stay, and the placeholder is reported as well.

`asdlc requirement list` is not changed. It still lists a requirement whose title is a placeholder, with the warning it gives whenever there are findings.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A title or value that only contains angle brackets as part of its text, such as `intent/<slug>`, is not reported. | R5, and the shape given in the design |
| The documents now on main still pass `asdlc document check`. | R7. On 112882b no title or value of a document under `intent/` or `examples/claims/intent/` is a placeholder |

## Open questions from intent

### Q1: Should a placeholder left in the text of a body, such as a task's, be reported too?
- answer: carried

Not decided. It is carried to C1. The requirements above cover titles and values only, as the intent's proposed outcome does.

## Areas of concern

### C1: A placeholder left in the text of a body still passes lint
- owner: asdlc-loop

A task whose `## What to build` or `## Done when` is still the template's text, or a spec whose `## Design` is, gets no finding about it from this spec. The spec of `generate-tasks` records that a placeholder left in a task's body is not a finding. Reporting body text needs a rule that tells a placeholder from angle brackets used in prose, tables and code, and the intent has not asked for it. The proposal is to leave bodies out of this intent and to capture a new one if a body placeholder gets through a review.

Decided 2026-12-25 by an agent in the owner's place: leave placeholders in body text out of this intent. If one gets through a review, it is captured as an intent of its own. Not taken: adding a requirement here that reports them.
