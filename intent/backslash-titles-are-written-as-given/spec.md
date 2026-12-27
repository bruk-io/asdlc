---
kind: spec
---
# Spec: A title with a backslash crashes the new commands or silently changes the title

## Requirements

### R1: A title given with `--title` appears in the new document's heading character for character

This holds for `asdlc intent new`, `spec new`, `plan new` and `task new`. `--title 'Keep C:\new working'` to `intent new` writes the one line `# Intent: Keep C:\new working`.

### R2: A title a `new` command takes from another document appears in the heading character for character

Without `--title`, `spec new` and `plan new <slug>` take the intent's title, and `task new` takes the title of the plan step the task is cut from.

### R3: A backslash in a title does not make a `new` command fail

`--title 'Match \d in paths'` exits 0 and writes the document, as does a title that ends in a backslash.

### R4: A title without a backslash is written as it is today

## Design

All four commands write the heading through `document` in `src/asdlc/domain/scaffold.py`. It passes the heading, title included, to `_HEADING.sub` as the replacement string, and `re` reads backslash escapes in a replacement string: `\d` raises `re.PatternError` and `\n` becomes a line break.

The change is to pass `sub` a function that returns the heading, because `re` inserts what a function returns as it is. Nothing is escaped or checked in `src/asdlc/cli.py`, so the change is in one place for a title from `--title`, from the intent or from a plan step.

`asdlc intent close` writes its heading through the same function, from the intent's title, so it is mended by the same change.

The proof is unit tests in `tests/domain/test_scaffold.py`, which exists, on plain strings: an invalid escape such as `\d`, a valid one such as `\n`, a group reference such as `\1`, and a backslash at the end.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A title without a backslash is written as it is today. | R4 |

## Open questions from intent

The intent has none.

## Areas of concern
