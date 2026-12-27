---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 2
---
# Task: Write a title's backslashes into the heading as given

## What to build

Step 1 of the plan. In `src/asdlc/domain/scaffold.py`, `document` builds the heading `# <Kind>: <title>` and passes it to `_HEADING.sub` as the replacement string, where `re` reads its backslashes: `\d` raises `re.PatternError` and `\n` becomes a line break. Pass `sub` a function that returns the heading instead, because `re` inserts what a function returns as it is. Keep `count=1`, and keep the template's heading when no title is given.

Nothing in `src/asdlc/cli.py` changes. `intent new`, `spec new`, `plan new`, `task new` and `intent close` all write through `_start`, which calls `scaffold.document`, whether the title came from `--title`, from the intent through `_title_of` or from a plan step.

In `tests/domain/test_scaffold.py`, add tests on plain strings, with no files and no git:

- `document` with each of these titles writes the line `# Task: <title>` exactly: `Match \d in paths` (an invalid escape), `Keep C:\new working` (a valid one), `Keep \1 and \g<0>` (group references), and a title that ends in a backslash. Write them as Python literals that hold one backslash where the title has one.
- A title read by `parse` (in `src/asdlc/domain/documents.py`) from an intent's heading, and one read from a plan's `### Step 1:` heading, each with a backslash, is written unchanged by `document`.

## Done when

- A test in `tests/domain/test_scaffold.py` shows `document` writing `# Task: <title>` exactly for each of the four titles above.
- A test there shows that a title with a backslash, read by `parse` from an intent's heading and from a plan's step heading, is written unchanged by `document`.
- In a throwaway clone of this repository, `uv run asdlc intent new scratch-title --author someone --title 'Match \d in paths'` exits 0 and prints `intent/scratch-title/intent.md`, whose heading is `# Intent: Match \d in paths`.
- The tests already in `tests/domain/test_scaffold.py` and `tests/test_templates.py` pass unchanged.
- `just check` passes, and its result is in the pull request.
