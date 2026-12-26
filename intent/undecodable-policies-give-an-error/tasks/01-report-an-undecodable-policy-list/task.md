---
kind: task
step: 1
delivers: [R1, R2, R3, R5]
size: 3
---
# Task: Report a policy list that is not UTF-8 as a list that cannot be read

## What to build

Step 1 of the plan. A `.asdlc/policies.md` that is not UTF-8 ends `asdlc policy list`, `asdlc document check`, `asdlc spec set` and `asdlc hook run lint` in a `UnicodeDecodeError` traceback. Make each report it as a list that cannot be read.

- `src/asdlc/io/files.py`: add `read_utf8(path) -> tuple[str | None, bool]`, giving the text, and whether the file is there and could not be decoded. With no file it gives `(None, False)`, and for one that is not UTF-8 `(None, True)`. It reads as `read_text` does, so a UTF-8 file gives the same text as today. It catches `UnicodeDecodeError` and nothing else. `read_text` stays as it is for its other callers. `io` imports nothing from `domain`.
- `src/asdlc/domain/policies.py`: `policies` takes a second argument, `undecodable`, False by default. When True it gives no policy and one `Finding` on `PATH` with the rule `policy-list`, saying that the file is not UTF-8. `spec_set` takes `list_undecodable`, False by default, and passes it on, so its refusal `<PATH> cannot be read: ...` covers this case.
- `src/asdlc/domain/lint.py`: `library_under_policies` takes `list_undecodable` and passes it to `policies`.
- `src/asdlc/cli.py`: read the list with `files.read_utf8` in `_checked`, `spec_set` and `policy_list`, and pass both values on. `_checked` serves `document check` and the lint hook (`_lint_hook`), so neither needs a change of its own.

The lint hook is covered although the intent does not name it: the spec's C1 records the decision to keep R5, made by an agent in the owner's place.

The intent `unreadable-document-gives-a-finding` also changes `library_under_policies` and `_checked` (its first task's pull request is #386, open when this task was cut). Whichever is built second builds on the first.

Not part of this task: a `spec.md` that is not UTF-8 (step 2), a `.md` file under `intent/` that cannot be read, and a list that cannot be read for another reason, such as permissions.

## Done when

- `tests/io/test_files.py` shows `read_utf8` giving the pair for a UTF-8 file, no file, and a file holding the byte `0xff`.
- `tests/domain/test_policies.py` shows the `policy-list` finding, and `spec_set` refusing with the list's path, when the list could not be decoded.
- `tests/domain/test_lint.py` shows that with such a list no name in a spec is judged and the documents are still checked.
- `tests/test_cli.py`, on a list holding `0xff`: `policy list` exits 1, prints nothing on stdout and names `.asdlc/policies.md` on stderr.
- `tests/test_cli.py`, on the same: `document check`, with and without a slug, exits 1 with a `policy-list` finding on `.asdlc/policies.md`.
- `tests/test_cli.py`, on the same: `spec set` exits 1, names the list and leaves the spec's bytes unchanged.
- `tests/test_cli.py`, on the same: the lint hook exits 0 and its feedback names `.asdlc/policies.md`.
- None of those runs prints a traceback.
- `just check` passes.
