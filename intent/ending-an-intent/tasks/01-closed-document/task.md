---
kind: task
step: 1
delivers: [R5, R6]
size: 2
---
# Task: The closed.md document and its lint

## What to build

Plan step 1. A closing is a new kind of document, `intent/<slug>/closed.md`, accepted by a person's merge.

- `src/asdlc/domain/documents.py`: add `Kind.CLOSED`, `closed.md` to `_FILES`, `author` as its one required key with nothing optional, no marks, `Closed` to the prefixes `_TITLE` strips, and `closed.md` to the "not a document" message.
- `src/asdlc/templates/closed.md` (new): frontmatter `kind: closed` and `author`, the heading `# Closed: <the intent's title>`, and `## Why` with a placeholder that opens and closes on one line, so `filled` drops it.
- `src/asdlc/domain/scaffold.py`: add `Closed` to `_KINDS`.
- `src/asdlc/domain/lint.py`: in `lint`, add a finding for a `closed.md` with no filled line under `## Why`, and one for a `closed.md` with no `intent.md` beside it.
- `CLAUDE.md`: the line for `src/asdlc/templates/` no longer says there are four documents.

## Done when

- `just check` passes, and its output is in the pull request.
- A `closed.md` without `author` is a finding.
- Lint reports a missing `## Why`, an empty one and the bare placeholder, and accepts a reason.
- Lint reports a `closed.md` with no `intent.md` beside it.
- `tests/domain/test_documents.py`, `tests/domain/test_scaffold.py`, `tests/domain/test_lint.py` and `tests/test_templates.py` cover the new kind.
- `uv run asdlc document check` on the documents on `main` prints nothing new.
