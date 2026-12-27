---
kind: plan
---
# Plan: A title with a backslash crashes the new commands or silently changes the title

## Files that change

- src/asdlc/domain/scaffold.py
- tests/domain/test_scaffold.py

## Order of work

### Step 1: Write the heading without reading the title's backslashes
- delivers: R1, R2, R3, R4

In `src/asdlc/domain/scaffold.py`, `document` builds the heading `# <Kind>: <title>` and passes it to `_HEADING.sub` as the replacement string, where `re` reads its backslashes. Pass `sub` a function that returns the heading instead, because `re` inserts what a function returns as it is. Keep `count=1`, and keep the template's heading when no title is given.

Nothing in `src/asdlc/cli.py` changes. `intent new`, `spec new`, `plan new`, `task new` and `intent close` all write through `_start`, which calls `scaffold.document`, whether the title came from `--title`, from the intent through `_title_of` or from a plan step.

In `tests/domain/test_scaffold.py`, add tests on plain strings, with no files and no git:

- `document` with each of these titles writes the line `# Task: <title>` exactly: `Match \d in paths` (an invalid escape), `Keep C:\new working` (a valid one), `Keep \1 and \g<0>` (group references), and a title that ends in a backslash. Write them as Python literals that hold one backslash where the title has one.
- A title read by `parse` from an intent's heading, and one read from a plan's `### Step 1:` heading, each with a backslash, is written unchanged by `document`.

Run `just check`.

## Risks

- The change is one call in one function that every document with a title is written through. The existing tests in `tests/domain/test_scaffold.py` and `tests/test_templates.py` must pass as they are.
- A title could still be changed before it reaches `document`, when it is read from an intent or a plan step. The second test covers that reading.
- The spec has no areas of concern.

## Proof

- R1: the first test in `tests/domain/test_scaffold.py`, which holds `Keep C:\new working`. All four commands reach `document` with `--title` through `_start`.
- R2: the second test in `tests/domain/test_scaffold.py`.
- R3: the first test, with `Match \d in paths` and the title that ends in a backslash. In a throwaway clone of this repository, `uv run asdlc intent new scratch-title --author someone --title 'Match \d in paths'` exits 0 and prints `intent/scratch-title/intent.md`, whose heading is `# Intent: Match \d in paths`.
- R4: the tests already in `tests/domain/test_scaffold.py` and `tests/test_templates.py` pass unchanged.
