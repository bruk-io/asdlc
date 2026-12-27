---
kind: spec
---
# Spec: Example headings inside '~~~' or four-backtick fences are read as real ones and fail a valid spec

## Requirements

In R1 to R4 and R7, a fence is closed by a line that starts with the same character as the line that opened it, at least as many times. "Heading" covers a cited heading (`R`, `Q`, `C`, `Step`), a line that nearly is one, a `## ` section heading and the `# ` title.

### R1: A heading inside a `~~~` fence is not read as a heading

`### R1: example` inside the fence gives no finding from `asdlc document check`, and `## Design` inside it starts no section.

### R2: A requirement inside a `~~~` fence is not listed by `asdlc requirement list`

### R3: A heading inside a four-backtick fence is not read as a heading

This holds when the fence wraps a three-backtick block, both inside that block and after it closes.

### R4: A requirement inside a four-backtick fence is not listed by `asdlc requirement list`

This holds when the fence wraps a three-backtick block.

### R5: A heading inside a three-backtick fence is read as text

This includes a `# ` line above the document's real title, which is read as the title today.

### R6: A heading after a closed fence of any of these three forms is read

A heading outside every fence is read as it is today.

### R7: `asdlc document check` reports a `~~~` fence, or one of four or more backticks, that is never closed

It exits 1, so a heading such a fence hides is not lost in silence. An unclosed fence of three backticks gets the findings it gets today.

## Design

Reproduced on main at 391a1f1 with `parse` on a spec's text:

- `### R1: example` inside `~~~` is read, and gives the numbering finding `[1, 1]`.
- `### R7: example` inside a three-backtick block inside a four-backtick one is read, and gives a numbering finding.
- A `# Spec: example` line inside a three-backtick fence, above the real title, is taken as the title.
- A `- Replaces: a.R1` line inside a three-backtick block inside a four-backtick one is reported as not read, although `lint-reports-unread-property-lines.R7` says a line inside a code fence is not.

The causes are all in `src/asdlc/domain/documents.py`. `items` and `sections` each toggle on any line that starts with three backticks, so they do not see `~~~`, and a three-backtick line closes a four-backtick fence. `title` does not look at fences at all. `unread_replaces` has a third reading, which knows `~~~` but not the length of the run.

- **One reading of a fence.** A new function in `documents.py` takes a body's lines and says which are inside a fence, the opening and closing lines included. A fence opens with a run of three or more backticks, or three or more `~`, and closes with a line that starts with a run of the same character at least as long. Text after the run is ignored on both lines, as it is today.
- **A fence never closed.** The function also says when the last fence is still open. `parse` makes that a finding when the fence was opened by `~~~` or by four or more backticks (R7).
- **Who uses it.** `items`, `sections`, `title` and `unread_replaces`. A section still keeps the lines of a fence that falls inside it, as `tests/domain/test_documents.py` expects.
- **Indentation is left as it is.** `items`, `sections` and `title` see a fence only at the start of a line. `unread_replaces` also sees an indented one. Which of these is right is part of C1.
- **Not changed.** `src/asdlc/domain/policies.py` has its own reading of fences for the policy list's table. It reads no headings as headings, so the intent does not reach it. `requirements` in `src/asdlc/domain/requirements.py` needs no change: it reads the items `parse` gives it.
- **Documents on main.** No Markdown file in the repository at 391a1f1 has a line starting with `~~~` or four backticks.
- **Tests.** Unit tests on plain text in `tests/domain/test_documents.py` for R1, R3, R5, R6 and R7, and for R2 and R4 on the requirements worked out from that text in `tests/domain`.

This spec ends no requirement in force.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A heading inside a three-backtick fence is still read as text. | R5 |
| A heading outside any fence is still read. | R6 |

## Open questions from intent

### Q1: Is this handled together with the intent about inline triple backticks and unclosed fences (pull request 195)?
- answer: carried

Carried to C1. That intent, `fence-does-not-hide-headings`, is on main and has no spec there yet.

## Areas of concern

### C1: This spec and `fence-does-not-hide-headings` both decide how a fence is read
- owner: Bruk Habtu

Its Q1 asks which forms of fence a document supports, including indented fences, `~~~` and longer ones, and both intents change the same lines of `documents.py`. Built apart, one could undo the other's reading. This spec is written so that it can stand alone: it covers `~~~` and longer runs at the start of a line, and leaves inline triple backticks, unclosed three-backtick fences and indented fences to that intent. Proposed: keep the two apart, and have that intent's spec build on the one reading made here.

Decided 2026-12-25 by an agent in the owner's place: keep the two apart, and have the spec for `fence-does-not-hide-headings` build on the one reading made here. Option not taken: handle the two intents in one spec.

### C2: An unclosed `~~~` fence would hide every later heading, and lint would pass
- owner: Bruk Habtu

Today `~~~` hides nothing, so a stray line starting with it is harmless. Once R1 is built, one with no closing line hides the rest of the document. An unclosed three-backtick fence already does this, and reporting it is the other intent's outcome. Until that is built, there is one more way to lose a heading in silence. Proposed: accept this, or build the two close together.

Decided 2026-12-25 by an agent in the owner's place: do not accept the gap. R7 has lint report an unclosed `~~~` or longer fence, so reading these fences lets no document pass that hides headings this way. The unclosed three-backtick fence is left to the other intent. Options not taken: accept the gap, or wait to build the two together.
