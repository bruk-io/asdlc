---
kind: task
step: 2
delivers: []
depends: [01-one-button-view]
size: 3
---
# Task: Print documents on main with their marks and links

## What to build

Step 2 of the plan, whole.

In `src/asdlc/domain/marks.py` (new), write a function that takes a document's text, its intent's slug and every document it can point at, and gives the spans in it: start, end, kind and target. Use `fences`, `items` and `frontmatter` in `src/asdlc/domain/documents.py`, and hold no second copy of their patterns.

- Marks, each of its own kind: requirement, question, concern and step headings; the property lines `replaces`, `answer`, `owner`, `delivers` and `intent`; the frontmatter; and the id of a requirement wherever the text names one.
- Links inside asdlc: a mention of a requirement, question, concern, step, intent or task. An id with no intent in front goes to the document's own intent.
- Links to GitHub: a mention of a file in the repository, or of a pull request.
- A target is given only when it exists, and nothing inside a code fence has one.

In `src/asdlc/cli.py`, add:

- `asdlc document list`, which prints every document on `main`.
- `asdlc document show <path>`, which prints one document on `main`, with its spans under `--json`.

Both read through `_remote_library`, after `_fetched`, so they answer about `main` in a checkout that is behind it. Shapes go in `src/asdlc/presentation/data.py`, lines in `src/asdlc/presentation/text.py`, and both commands in the README's table of commands.

Tests: `tests/domain/test_marks.py` (new), and `tests/test_review.py` (new) for the two commands run on a real repository. Task 03 also adds to `tests/test_review.py`, and whichever merges second resolves the conflict.

It is a 3. The parser is there and the kinds are listed. The work is in the cases.

## Done when

- `just check` passes, and its output is in the pull request.
- `tests/domain/test_marks.py` has a case for each kind of mark and each kind of link, for an id with and without its intent, for a mention of something that does not exist, and for a mention in a code fence.
- In a checkout that is behind `main`, both commands answer with what is on `main`.
- After each command, the files, the checked-out branch and the local branches are as they were.
- `asdlc document show` on a path that is not a document on `main` exits 3 and says so.
