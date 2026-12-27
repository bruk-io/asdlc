---
kind: intent
author: asdlc-loop
---
# Intent: Inline triple backticks or an unclosed fence hides later headings and lint passes

## Problem

A line that starts with inline triple backticks, or a code fence that is never closed, hides every later heading in a document, and `asdlc document check` passes.

Reproduced on main at 18206b0:

- A spec with the line "```just check``` exits 0." before `### R2` and `### R3` gives no findings, and only `R1` exists.
- A spec with an unclosed fence before `### R2` gives no findings, and only `R1` exists.
- An intent with a line starting with inline triple backticks before `## Constraints`, and a spec with no row for its constraint, gives no findings. Without that line, the missing row is reported.

A plan that delivers a hidden id would report it later, but a spec with no plan passes lint.

## Proposed outcome

- A line that starts with inline triple backticks hides no later heading or section.
- A document with a code fence that is never closed is not passed in silence by `asdlc document check`.
- A heading inside a properly closed code fence is still text.

## Affected users and systems

People and agents who write documents, and whoever merges them. The documents' parser, and everything that reads requirements, questions, concerns, steps and sections from it.

## Constraints

- The documents in the worked example and already on main still pass `asdlc document check`.
- A heading inside a properly closed code fence is never read as a heading.

## Open questions

### Q1: Which forms of code fence does a document support, for example indented fences, `~~~`, or fences longer than three backticks?
