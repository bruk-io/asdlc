---
kind: task
step: 1
delivers: [R1, R2]
size: 3
---
# Task: Refuse a --root that does not exist

## What to build

Step 1 of `intent/missing-root-is-an-error/plan.md`: `asdlc document check` and `asdlc requirement list` refuse a `--root` that does not exist. Today both exit 0 and print nothing, because `files.document_texts` finds nothing under a folder with no `intent/`. A `--root` that is a file is already refused by click, through `file_okay=False` in `universal`.

- `src/asdlc/domain/roots.py` (new): the decision for the two commands as a pure function. It takes plain facts about the root and returns why it is refused, or nothing. The first fact and refusal is that the root is not a folder. `domain` words nothing for the person, so return a value that says which refusal it is (an enum, as `build.Stop` is one), with anything the message needs. Step 2 adds more facts and refusals to it.
- `src/asdlc/io/files.py`: a function that says whether a path is a folder.
- `src/asdlc/presentation/text.py`: the message for a missing folder, which names it.
- `src/asdlc/cli.py`: a helper that reads the facts, calls the function in `roots` and raises `click.UsageError` with the message, which exits 2 with stdout empty, as `_top` does. Call it first in `document_check`, before `_checked`, and first in `requirement_list`, before `_requirements`. Do not put it in `_library` or `_requirements`: `requirement show` and other commands go through them and keep their behaviour.

## Done when

- `asdlc document check` with a `--root` that does not exist exits 2, names the folder on stderr and prints nothing on stdout.
- `asdlc requirement list` with a `--root` that does not exist does the same.
- `tests/domain/test_roots.py` (new) covers the refusal and the pass on plain data.
- `tests/io/test_files.py` covers the folder function.
- `tests/test_cli.py` runs each command once with a `--root` that does not exist.
- No other command's behaviour changes.
- `just check` passes.
