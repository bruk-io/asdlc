---
kind: spec
---
# Spec: Inline triple backticks or an unclosed fence hides later headings and lint passes

## Requirements

"Inline triple backticks" are a run of three or more backticks, at the start of a line or after spaces or tabs, with another backtick later on the same line, as in "```just check``` exits 0.". "Heading" covers a cited heading (`R`, `Q`, `C`, `Step`), a `## ` section heading and the `# ` title.

### R1: A line that starts with inline triple backticks hides no later heading

A requirement after such a line is listed, and a constraint under a `## Constraints` that follows one still needs its row in the spec.

### R2: A line that starts with inline triple backticks closes no fence

Inside a fence opened by three backticks, a heading that follows such a line and comes before the fence's closing line is not read.

### R3: `asdlc document check` reports every code fence opened at the start of a line that is never closed
- replaces: other-code-fences-hide-examples.R7

It exits 1. This covers a fence of three backticks, which gets no finding today, as well as one of `~~~` or of four or more backticks.

## Design

Reproduced on main at 64be351 with `parse` on a spec's text:

- "```just check``` exits 0." before `### R2` and `### R3` leaves only `R1`, with no finding.
- A three-backtick line that is never closed, before `### R2`, leaves only `R1`, with no finding.
- A three-backtick fence holding "```x``` y" and then `### R9: e` reads `R9` as a requirement.

Much of the reading is already there. `fences` in `src/asdlc/domain/documents.py` says which lines are in a fence and whether one is left open, and `items`, `sections`, `title`, `unread_replaces` and `constraint_items` all use it.

- **Inline runs.** `fences` passes over a line whose backtick run has another backtick later on the line: it neither opens nor closes a fence (R1, R2). This is how Markdown reads a backtick opening. A `~~~` line is read as it is today.
- **Fences never closed.** `parse` drops its exception for an open run of exactly three backticks, so the `fence` finding covers it (R3).
- **Not changed.** A closing line with other text after its run, and no further backtick, still closes a fence. `constraint_items` still reads the lines after a fence that is never closed. `src/asdlc/domain/policies.py` reads fences its own way, for the policy list's table only, and reads no headings.
- **Documents on main.** At 64be351 no document under `intent/` or `examples/` leaves a fence open, and none has a line of inline triple backticks. `asdlc document check` passes on the repository and on `examples/claims`.
- **Tests.** Cases for R1, R2 and R3 in `tests/domain/test_documents.py`. `test_a_closed_fence_or_an_unclosed_three_backtick_one_is_no_fence_finding` there expects no finding for an unclosed three-backtick fence, so that case changes with R3.

R3 ends `other-code-fences-hide-examples.R7` and keeps what it promised for `~~~` and longer fences. What ends is its last sentence, that an unclosed three-backtick fence gets the findings it got before.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The documents in the worked example and already on main still pass `asdlc document check`. | R3 and the Design: none of them leaves a fence open. |
| A heading inside a properly closed code fence is never read as a heading. | Met for a fence opened at the start of a line, by R2 and `other-code-fences-hide-examples.R1`, `.R3` and `.R5`. An indented run is not a fence for headings (C1). |

## Open questions from intent

### Q1: Which forms of code fence does a document support, for example indented fences, `~~~`, or fences longer than three backticks?
- answer: carried

In part answered by the code and the requirements in force: runs of three or more backticks or `~` at the start of a line are fences (`other-code-fences-hide-examples.R1` to `.R7`). Whether an indented fence is one is carried to C1, where it is decided: for headings it is not.

## Areas of concern

### C1: A heading inside an indented fence is still read as a heading
- owner: Bruk Habtu

`items`, `sections` and `title` see a fence only at the start of a line, while `constraint_items` and `unread_replaces` also see an indented one. So a `### R2: example` line at the start of a line, between two indented runs, is read as a requirement. The constraint says a heading inside a properly closed code fence is never read as one, and nothing says whether an indented fence is such a fence. As drafted, the constraint is not met for it, and an indented fence that is never closed gets no finding.

The spec of `other-code-fences-hide-examples` left indented fences to this intent.

**Decided 2026-12-25 by an agent in the owner's place:** for headings, a fence starts at the start of a line. The constraint's "properly closed code fence" is read as such a fence, and this spec is otherwise as drafted.

Reason: it is how headings are read today, so nothing that lint reads or refuses changes for an indented run. A stray indented run cannot then start hiding headings, which is the fault this intent is about.

Not taken: reading indented fences for headings too and reporting one never closed, which needs a further requirement and a rule for whether an indented run closes a fence opened at the start of a line.
