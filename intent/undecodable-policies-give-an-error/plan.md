---
kind: plan
---
# Plan: A policy list or spec that is not UTF-8 ends in a Python traceback

## Files that change

- src/asdlc/io/files.py
- src/asdlc/domain/policies.py
- src/asdlc/domain/lint.py
- src/asdlc/cli.py
- tests/io/test_files.py
- tests/domain/test_policies.py
- tests/domain/test_lint.py
- tests/test_cli.py

## Order of work

### Step 1: A policy list that is not UTF-8 is reported as a list that cannot be read
- delivers: R1, R2, R3, R5

In `src/asdlc/io/files.py`, add `read_utf8(path) -> tuple[str | None, bool]`: the text, and whether the file is there and could not be decoded. With no file it gives `(None, False)`, and for one that is not UTF-8 `(None, True)`. It reads as `read_text` does, so a UTF-8 file gives the same text as today. It catches `UnicodeDecodeError` and nothing else. `read_text` stays as it is for its other callers.

In `src/asdlc/domain/policies.py`, `policies` takes a second argument, `undecodable`, False by default. When it is True it gives no policy and one `Finding` on `PATH` with the rule `policy-list`, saying that the file is not UTF-8. `spec_set` takes `list_undecodable`, False by default, and passes it on, so its refusal `<PATH> cannot be read: ...` covers this case.

In `src/asdlc/domain/lint.py`, `library_under_policies` takes `list_undecodable` and passes it to `policies`.

In `src/asdlc/cli.py`, read the list with `files.read_utf8` in `_checked`, `spec_set` and `policy_list`, and pass both values on. `_checked` serves `document check` and the lint hook, `_lint_hook`, so neither needs a change of its own.

Tests: the reader in `tests/io/test_files.py`, the finding and the refusal in `tests/domain/test_policies.py`, that no name in a spec is judged and the documents are still checked in `tests/domain/test_lint.py`, and in `tests/test_cli.py` `policy list`, `document check` with and without a slug, `spec set` and the lint hook, each on a list holding the byte `0xff`.

### Step 2: `spec set` refuses a spec that is not UTF-8
- delivers: R4

In `src/asdlc/io/files.py`, `read_exact`, which only `spec_set` in `cli.py` calls, gives the same pair as `read_utf8` and still changes no line ending.

In `src/asdlc/domain/policies.py`, `spec_set` takes `spec_undecodable`, False by default. After the check that the spec is on main, and before the check that there is no spec, it returns a `Refusal` naming the spec's path and saying it is not UTF-8. `no_spec` stays False, so the exit status is 1 and not 3.

In `src/asdlc/cli.py`, `spec_set` passes both values of `read_exact` to `policies.spec_set`.

Tests: the reader, line endings included, in `tests/io/test_files.py`, the refusal and a spec on main in `tests/domain/test_policies.py`, and in `tests/test_cli.py` `spec set` on a spec holding the byte `0xff`, which leaves its bytes unchanged.

## Risks

- The riskiest step is 1: `policies` and `library_under_policies` serve `policy list`, `document check`, the lint hook and `spec set`, so a mistake there reaches all four. With `undecodable` False, each has to behave as it does today, which keeps the constraint that UTF-8 files are read as they are today.
- The intent `unreadable-document-gives-a-finding` also changes `library_under_policies` and `_checked`. Its first task has an open pull request, #386, as this plan is written. Whichever is built second builds on the first.
- A list that cannot be read for another reason, such as permissions, still ends in a traceback. The spec leaves that unchanged.
- C1: the lint hook is covered although the intent does not name it. The spec records the decision to keep R5, made by an agent in the owner's place.

## Proof

- R1: `tests/test_cli.py`, `policy list` on a list holding `0xff` exits 1, prints nothing on stdout, and names `.asdlc/policies.md` on stderr with no traceback.
- R2: `tests/test_cli.py`, `document check` with and without a slug exits 1 with a `policy-list` finding on `.asdlc/policies.md`. `tests/domain/test_lint.py`, no name in a spec is judged and other findings are still given.
- R3: `tests/test_cli.py`, `spec set` with such a list exits 1, names the list, and leaves the spec's bytes unchanged.
- R4: `tests/test_cli.py`, `spec set` on a `spec.md` holding `0xff` exits 1, names the spec, and leaves its bytes unchanged.
- R5: `tests/test_cli.py`, the lint hook with such a list exits 0 and its feedback names `.asdlc/policies.md`.
- All: `just check` passes.
