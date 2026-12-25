---
kind: task
step: 3
delivers: [R4, R5, R6]
depends: [01-policy-list]
size: 3
---
# Task: asdlc spec set writes the names into a spec

## What to build

Step 3 of the plan, on top of task 01, which adds `src/asdlc/domain/policies.py`.

- `src/asdlc/domain/scaffold.py`: a function that takes a document's text and the names, and writes `policies: [a, b]`, or `policies: []`. An existing line is replaced where it is, a missing one is added under `kind:`, and no other byte changes.
- `src/asdlc/domain/policies.py`: the decision. From the spec's text (or None), whether it is on `main`, the list's text and the names asked for, return the new text or a refusal with its reason. Names are kept in the order given, each once. It refuses a name that is not a policy in use, a list that cannot be read, malformed frontmatter and a spec on `main`, all with status 1, and a slug with no spec with status 3.
- `src/asdlc/cli.py`: `spec set <slug>` with a repeatable `--policy`. Copy the order of `asdlc task start`: read once, decide, then write. Get the repository and ref from `_repository`, which exits 4 with no main, and ask `git.documents_on(root, ref)` whether `intent/<slug>/spec.md` is there, without fetching. A refused run leaves the file as it was. Success prints the file's path, as `asdlc spec new` does. `asdlc spec new` does not change.
- `README.md`: add `asdlc spec set` to the command table.

## Done when

- `tests/domain/test_scaffold.py` shows the line replaced in place or added under `kind:`, with the rest unchanged.
- `tests/domain/test_policies.py` has each refusal and its reason, a spec on `main` among them.
- `tests/test_cli.py` shows repeated `--policy`, their order, `[]` with none given, and the path printed.
- `tests/test_cli.py` shows exit 1 or 3 with the file unchanged, a spec on `main` refused on a real repository, and exit 4 with no main.
- `asdlc spec new` is unchanged.
- `just check` passes.
