---
kind: spec
---
# Spec: A misplaced or mistyped replaces line is silently ignored

## Requirements

In R1 to R5 and R7, the line's value begins with a requirement id, such as `R1` or `a.R1`, in either case. A list item such as `- Replaces: the old script` is ordinary prose and is not reported.

### R1: A `- replaces:` line with no space after the colon takes effect or is reported

The line is `- replaces:a.R1` under a requirement's heading. It takes effect when `a.R1` reads as replaced. It is reported when `asdlc document check` gives a finding that names the document holding it. Which of the two is C2.

### R2: A `- Replaces:` line takes effect or is reported

The line is `- Replaces: a.R1` under a requirement's heading. "Takes effect" and "reported" are as in R1.

### R3: A `* replaces:` line takes effect or is reported

The line is `* replaces: a.R1` under a requirement's heading.

### R4: A `- replaces:` line after a detail paragraph takes effect or is reported

The line is `- replaces: a.R1`, written after a paragraph under a requirement's heading.

### R5: A `- replaces:` line under no requirement heading is reported

A line in a spec's Design section, for example, replaces nothing, and `asdlc document check` says so and names the document.

### R6: A `- replaces:` line directly under its requirement's heading takes effect and is not reported

As it does today, with any other properties under the same heading.

### R7: A line of any of these shapes inside a code fence is not reported and replaces nothing

### R8: The documents in the worked example and on main pass `asdlc document check`

## Design

Today `items` in `src/asdlc/domain/documents.py` reads properties only from the unbroken run of lines under a cited heading that match `- key: value`, with a lower-case key and a space after the colon. Every other line is detail. So the four lines in the intent are read as text, and nothing looks at them again. This was reproduced on main at 2d8aff2: each gives no finding and leaves `a.R1` in force, and the correct line replaces it.

As decided under C1 and C2:

- **Report, do not accept.** One way to write the line stays the only way that counts, and `requirements` in `src/asdlc/domain/requirements.py` does not change.
- **Where.** `parse` in `src/asdlc/domain/documents.py` adds a finding under its `property` rule, for a spec only. It is made for each line outside a code fence that is a list item beginning with `replaces` and a colon, in any case, whose value begins with a requirement id (`R<n>` or `<intent>.R<n>`, in either case, in backticks or not), and that was not read as a property of a heading. A list item here is `-`, `*` or `+`, at any indentation, with or without space before the colon. That also covers `- replaces : a.R1` and an indented line, which are ignored today too.
- **Message.** It quotes the line and says to write `- replaces: <intent>.R<n>` directly under the requirement's heading.
- **No second finding.** A correct line directly under a question or a concern is read as a property there, and the `property` rule already reports it.
- **Fences.** For this check, a fence is opened by a line whose first non-blank characters are three backticks or `~~~`, and closed by the next such line with the same marker, so an indented or `~~~` example is not reported. How headings are read inside fences is left as it is (C4).
- **Tests.** Unit tests on plain text in `tests/domain/test_documents.py`, one for each requirement from R1 to R7. `just check` runs `asdlc document check` on the worked example, which covers part of R8. The rest of R8 is `asdlc document check` at the repository's root.

No spec or plan under `intent/` or `examples/` on main at 2d8aff2 has a line that the new check would report.

This spec ends no requirement in force. `generate-spec.R17` and `generate-spec.R18` report other slips and stay as they are.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The documents in the worked example and already on main still pass `asdlc document check`. | R8 |
| A line inside a code fence is still text, not a property. | R7, and the Design's fence reading |

## Open questions from intent

### Q1: Does this cover the other properties too (`answer`, `owner`, `delivers`, `intent`), or only `replaces`?
- answer: carried

Carried to C1.

### Q2: Should a mistyped line be accepted as meant, or only reported?
- answer: carried

Carried to C2. The intent's outcome allows either, and R1 to R4 are written so that either meets them.

## Areas of concern

### C1: The other properties may be ignored in the same way
- owner: Bruk Habtu

The requirements cover `replaces` only, which is all the intent's problem and outcomes name. The other properties are read by the same code. Some slips in them already show up indirectly: a concern with no readable owner is reported, and so is an intent's question with no readable answer. Proposed: keep this work to `replaces`, and capture another intent if a slip in `delivers` or `intent` proves to go unnoticed.

Decided 2026-12-25 by an agent in the owner's place: keep this work to `replaces`, as proposed. Not taken: covering the other properties, which the intent's problem and outcomes do not name. A slip found in one of them gets an intent of its own.

### C2: Accepting a mistyped line or only reporting it
- owner: Bruk Habtu

Accepting it saves a correction, but gives each property several spellings, and a line meant as detail could then end a requirement. Reporting keeps one spelling and costs the author an edit. Proposed: report only.

Decided 2026-12-25 by an agent in the owner's place: report only, as proposed. Not taken: accepting other spellings, which could let a line meant as detail end a requirement.

### C3: Some mistyped lines would still be silent
- owner: Bruk Habtu

The intent says "mistyped" and lists four lines. The proposed check does not catch a misspelt key lower than the heading's property lines, such as `- replace: a.R1` after a paragraph, or a line with no list marker. Proposed: leave these, since guessing at misspellings would also report ordinary prose.

Decided 2026-12-25 by an agent in the owner's place: leave a misspelt key and a line with no list marker unreported, as proposed. Not taken: guessing at misspellings, which would report ordinary prose.

### C4: Two open intents decide how fences are read
- owner: Bruk Habtu

`fence-does-not-hide-headings` asks which forms of fence a document supports, and `other-code-fences-hide-examples` covers `~~~` and four-backtick fences. The fence reading proposed here is for this check only. Whichever is built second should use one reading for both. An unclosed fence would also hide a mistyped line, which is left to `fence-does-not-hide-headings`.

Decided 2026-12-25 by an agent in the owner's place: use the fence reading in the design for this check alone, with a fence closed only by the marker that opened it, so that one marker inside the other's block cannot hide a later line. Whichever fence intent is built second brings the readings together. Not taken: settling how headings read fences here, which is those intents' question.
