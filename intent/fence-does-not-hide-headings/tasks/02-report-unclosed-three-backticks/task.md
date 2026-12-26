---
kind: task
step: 2
delivers: [R3]
depends: [01-pass-over-inline-runs]
size: 1
---
# Task: Report a three-backtick fence that is never closed

## What to build

Step 2 of `intent/fence-does-not-hide-headings/plan.md`. It is built after `01-pass-over-inline-runs`, or a line of inline triple backticks would be reported as a fence never closed.

In `parse`, in `src/asdlc/domain/documents.py`, report `fence` whenever `fences(body.split("\n"))` leaves a run open: drop `and unclosed != "```"` and the comment above it. The message stays as it is. The call stays without `indented`, so an indented fence never closed still gets no finding (the spec's C1).

In `tests/domain/test_documents.py`, `test_a_closed_fence_or_an_unclosed_three_backtick_one_is_no_fence_finding` expects no finding for an unclosed three-backtick fence. Take that case out of it, take "or an unclosed three-backtick one" out of its name, and add the three-backtick run to the runs of `test_a_long_or_tilde_fence_never_closed_is_a_finding`, renaming it to fit.

This ends `other-code-fences-hide-examples.R7`, as the spec's R3 says. A document with a stray three-backtick line, which passes today, fails `asdlc document check` once this is built, in any repository that uses asdlc.

## Done when

- A test shows that an unclosed fence of three backticks, of four or more backticks, or of `~~~` gives the `fence` finding.
- A closed fence, and an indented fence never closed, still give no `fence` finding, and a test shows it.
- `uv run asdlc document check` on a repository whose spec has an unclosed three-backtick fence prints the `fence` finding and exits 1.
- `uv run asdlc document check` on this repository and on `examples/claims` prints nothing.
- `just check` passes.
