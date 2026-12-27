---
kind: task
step: 2
delivers: [R4]
size: 2
---
# Task: Refuse spec set on a spec that is not UTF-8

## What to build

Step 2 of the plan. `asdlc spec set <slug>` ends in a `UnicodeDecodeError` traceback when the intent's `spec.md` is not UTF-8. Make it refuse instead.

- `src/asdlc/io/files.py`: `read_exact`, which only `spec_set` in `cli.py` calls, returns `tuple[str | None, bool]`: the text, and whether the file is there and could not be decoded. With no file it gives `(None, False)`, and for one that is not UTF-8 `(None, True)`. It still changes no line ending, and it catches `UnicodeDecodeError` and nothing else. `io` imports nothing from `domain`.
- `src/asdlc/domain/policies.py`: `spec_set` takes `spec_undecodable`, False by default. After the check that the spec is on main, and before the check that there is no spec, it returns a `Refusal` naming the spec's path and saying it is not UTF-8. `no_spec` stays False, so the exit status is 1 and not 3.
- `src/asdlc/cli.py`: `spec_set` passes both values of `read_exact` to `policies.spec_set`.

A policy list that is not UTF-8 is step 1, a task of its own. Both tasks change `spec_set` in `domain/policies.py` and in `cli.py`, but neither needs what the other builds.

## Done when

- `tests/io/test_files.py` shows `read_exact` giving the pair for a UTF-8 file with its line endings kept, no file, and a file holding the byte `0xff`.
- `tests/domain/test_policies.py` shows `spec_set` refusing a spec that could not be decoded, with its path and `no_spec` False.
- `tests/domain/test_policies.py` shows that such a spec on main is refused for being on main.
- `tests/test_cli.py`, `spec set` on a `spec.md` holding `0xff` exits 1, names the spec, prints no traceback and leaves its bytes unchanged.
- `just check` passes.
