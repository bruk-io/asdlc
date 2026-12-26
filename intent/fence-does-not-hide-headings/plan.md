---
kind: plan
---
# Plan: Inline triple backticks or an unclosed fence hides later headings and lint passes

## Files that change

- src/asdlc/domain/documents.py
- tests/domain/test_documents.py
- tests/domain/test_lint.py

## Order of work

### Step 1: Stop reading a line of inline triple backticks as a fence
- delivers: R1, R2

In `src/asdlc/domain/documents.py`, change `fences(lines, *, indented=False)` so that it passes over a line whose run is of backticks and has another backtick later on the same line, as in "```just check``` exits 0.". Such a line opens no fence and closes none. It counts as an ordinary line, so it is among the fenced lines only when it falls inside a fence another line opened. This holds with and without `indented`. A `~~~` line is read as it is today. Say the rule in the docstring of `fences`.

Nothing that calls `fences` changes: `items`, `sections`, `title` and `constraint_items`, `unread_replaces` and `parse` all take the new reading from it.

Add tests on plain text in `tests/domain/test_documents.py`:

- `fences` on an inline run at the start of a line, and after spaces with `indented=True`, gives no fenced line and no open run.
- `fences` on a three-backtick fence that holds an inline run is still open at that line and closes at the real closing line.
- `parse` on a spec with an inline run before `### R2` and `### R3` gives all three requirements, and on a fence that holds "```x``` y" and then `### R9: e` gives no `R9`.

Add a test in `tests/domain/test_lint.py`, beside `test_a_constraint_after_a_long_fence_needs_a_row`: an intent with an inline run before `## Constraints`, and a spec with no row for its constraint, gives the `constraints` finding.

### Step 2: Report a three-backtick fence that is never closed
- delivers: R3

It comes after step 1, or a line of inline triple backticks would be reported as a fence never closed.

In `parse`, in `src/asdlc/domain/documents.py`, report `fence` whenever `fences(body.split("\n"))` leaves a run open: drop `and unclosed != "```"` and the comment above it. The message stays as it is. The call stays without `indented`, so an indented fence never closed still gets no finding (C1).

In `tests/domain/test_documents.py`, `test_a_closed_fence_or_an_unclosed_three_backtick_one_is_no_fence_finding` expects no finding for an unclosed three-backtick fence. Take that case out of it, take "or an unclosed three-backtick one" out of its name, and add the three-backtick run to the runs of `test_a_long_or_tilde_fence_never_closed_is_a_finding`, renaming it to fit.

## Risks

- Step 2 is the riskiest: a document with a stray three-backtick line, which passes today, fails `asdlc document check` once it is built. That is what R3 asks for. It can happen in any repository that uses asdlc, not only this one.
- Step 1 also changes what `constraint_items` and `unread_replaces` read, which call `fences` with `indented=True`. After an indented line of inline triple backticks, a `*`, `+` or numbered constraint or an unread `replaces` line that was taken as inside a fence can now be read, and a later plain three-backtick line opens a fence where it closed one before.
- A closing line with other text after its run, and no further backtick, still closes a fence. The spec leaves that as it is.
- C1: for headings a fence starts at the start of a line. A `### R2:` line at the start of a line between two indented runs is still read, and an indented fence never closed gets no finding. The spec records this as decided, so no step changes it.

## Proof

- R1: the tests of step 1: `parse` on a spec in `tests/domain/test_documents.py` lists the requirements after an inline run, and the case in `tests/domain/test_lint.py` gives the `constraints` finding.
- R2: the tests of step 1 in `tests/domain/test_documents.py`: an inline run inside a three-backtick fence leaves it open, and the heading after it is not read.
- R3: the tests of step 2 in `tests/domain/test_documents.py`: an unclosed fence of three or four backticks or of `~~~` gives the `fence` finding. `uv run asdlc document check` on a repository whose spec has an unclosed three-backtick fence prints it and exits 1.
- `just check`, and `uv run asdlc document check` on the repository, pass: the documents on `main` and in `examples/claims` still have no finding.
