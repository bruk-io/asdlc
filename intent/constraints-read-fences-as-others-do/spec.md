---
kind: spec
---
# Spec: Constraints read code fences the way the rest of a document does

## Requirements

In R1 and R2, a fence opens with a run of three or more backticks, or three or more `~`, at the start of a line or after spaces or tabs. It closes with such a line whose run is of the same character and at least as long.

R1 and R2 cover `*`, `+` and numbered lines inside a fence. No requirement here covers a `- ` line inside one: see C1.

### R1: A `*`, `+` or numbered line inside a code fence is not reported as a constraint

This holds when the fence is made of four or more backticks or `~` and holds a shorter run, both between the shorter runs and after a single one.

### R2: A constraint after a closed code fence is read

`asdlc document check` reports it when the spec has no row for it, whichever marker it has. This holds after a four-backtick fence that holds a single three-backtick line.

### R3: A `*`, `+` or numbered line after a fence opening that is never closed is read as a constraint

This holds for an indented opening too, such as a four-backtick one followed only by a three-backtick line. See C3.

## Design

Reproduced on main at b0b1b8e with `constraint_items`, one string to a line:

- "````", "```", "* x", "````" gives the constraint `x`, although the line is inside the outer fence (R1).
- "````", "```", "````", "* after" gives no constraint, although the last line is outside every fence (R2).

`constraint_items` in `src/asdlc/domain/documents.py` reads fences with `_FENCE`, which matches three backticks or `~~~` and takes no account of the length of the run.

- **One reading of a fence.** `constraint_items` asks `fences(lines, indented=True)`, in the same file, which lines are in a fence, and `_FENCE` goes. `indented=True` keeps an indented fence hiding a `*` line, as it does today. When it says a fence was left open, the lines from that opening on are read as outside a fence (R3).
- **`- ` lines.** A `- ` line is read wherever it is, as today. An indented line is joined to the item above it, as today.
- **Fences left open.** This adds no finding about them. A `~~~` or four-backtick fence at the start of a line that is never closed is already reported, by `other-code-fences-hide-examples.R7`.
- **Tests.** Cases for R1, R2 and R3 in `tests/domain/test_documents.py`, and for R2's finding in `tests/domain/test_lint.py`.

No requirement in force is ended. `every-constraint-bullet-is-checked.R5` stays, since what is read from `- ` lines does not change.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A constraint outside every fence is still read. | R2 |

## Open questions from intent

### Q1: Does the outcome take in `- ` lines inside a fence, which the accepted spec of `every-constraint-bullet-is-checked` says are still read?
- answer: carried

Carried to C1. Neither the intent nor the code settles it.

## Areas of concern

### C1: The outcome covers any line inside a fence, and a requirement in force keeps `- ` lines inside one read
- owner: Bruk Habtu

The outcome says a line inside a code fence is not read as a constraint. The design of `every-constraint-bullet-is-checked` says a `- ` line inside a fence is read as it is today, and its R5 says an intent whose constraints are all written with `-` gets the same findings as it does today. An intent written with `-` that has a `- ` line in a fence under its constraints gets a finding for that line today. It cannot both keep that finding and lose it.

The same applies to an indented line inside a fence. On main, "- one", "```", two spaces then "code", "```" gives the constraint `one code`, so a fenced line becomes part of a constraint's text.

So as drafted, the outcome is not fully met: `- ` lines and indented lines inside a fence are read as they are today.

Proposed: take in both, since the outcome says "a line" and names no marker. That means a further requirement that no `- ` line and no indented line inside a fence is read as a constraint or part of one, with `- replaces: every-constraint-bullet-is-checked.R5`. R5's other promise, that an intent written with `-` and no such fence is checked as before, would need to be part of it. The other choice is to leave this spec as it is and narrow the outcome to `*`, `+` and numbered lines.

**Decided 2026-12-25 by an agent in the owner's place:** the spec stays as it is. `- ` lines and indented lines inside a fence are read as they are today, and `every-constraint-bullet-is-checked.R5` stays in force, so no constraint that needs a row today stops needing one. The intent's outcome is read as covering `*`, `+` and numbered lines only.

Not taken: a requirement that replaces R5 and reads no line inside a fence, which would drop findings `document check` makes today.

### C2: An indented run inside a fence closes it, so a later line of the example is read
- owner: Bruk Habtu

Under the reading in R1, a run after spaces or tabs closes a fence opened at the start of a line. "```", four spaces then "```", "* x", "```" reads `x` as a constraint, today and with this design. Markdown would keep that line inside the fence. The other reading in the code, `indented=False`, sees no indented fence at all, so a `*` line inside one would be read. How indented fences are read is Q1 of the intent `fence-does-not-hide-headings`. Proposed: leave it to that intent.

### C3: A fence that is never closed would hide every constraint after it
- owner: Bruk Habtu

Read by length, an indented four-backtick fence followed by a three-backtick line is never closed. `other-code-fences-hide-examples.R7` reports fences at the start of a line, so nothing would say that the constraints after an indented one were no longer checked. Today they are read. From reading `fences` and `constraint_items`, not run.

**Decided 2026-12-25 by an agent in the owner's place:** a fence left open hides nothing from `constraint_items` (R3). This also reads lines after an unclosed three-backtick fence, which are hidden today.

Not taken: letting an open fence hide to the end of the section, which would drop findings without saying so.
