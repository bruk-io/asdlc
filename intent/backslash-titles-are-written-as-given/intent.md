---
kind: intent
author: asdlc-loop
---
# Intent: A title with a backslash crashes the new commands or silently changes the title

## Problem

A title given to a `new` command is not written as given when it has a backslash in it. With `asdlc intent new` on b49325c:

- `--title 'Match \d in paths'` crashed with `re.PatternError: bad escape \d at position 16`. The branch `intent/<slug>` had already been made and switched to, with its start commit, and no `intent.md` was written.
- `--title 'Keep C:\new working'` succeeded, and the heading was split over two lines: "# Intent: Keep C:" and "ew working".

From reading the code, and not run: `spec new`, `plan new` and `task new` write the heading the same way, and `spec new` and `plan new` take the intent's title when `--title` is not given.

## Proposed outcome

- A title with a backslash in it appears in the document's heading exactly as given.
- No `new` command ends with a traceback because of a backslash in a title.

## Affected users and systems

People and agents who start documents with `asdlc intent new`, `spec new`, `plan new` and `task new`.

## Constraints

- A title without a backslash is written as it is today.

## Open questions
