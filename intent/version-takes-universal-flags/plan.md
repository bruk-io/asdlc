---
kind: plan
---
# Plan: asdlc version rejects the flags every command is meant to take

## Files that change

- src/asdlc/cli.py
- src/asdlc/presentation/data.py
- tests/test_cli.py
- README.md

## Order of work

### Step 1: Give version the universal flags
- delivers: R1, R2, R3, R4, R5, R6, R7, R8

In `src/asdlc/cli.py`, `show_version` takes the `universal` decorator and renders through `output.single`, with the version as both the text and the identifier. A new function, `version`, in `src/asdlc/presentation/data.py` builds the `--json` object with one field, `version`. `tests/test_cli.py` gains a run for each flag, one of `--json` and one of `-h`. `README.md` adds `version` to the commands whose `--json` is one object.

## Risks

A script that reads the output of `asdlc version` with no flags would break if the text changed, so the test of that run stays as it is. The step is small and there is no other risk of note.

## Proof

All in `tests/test_cli.py`, run by `just check`.

- R1: `version --json` exits 0 and prints an object whose `version` is what `version` prints.
- R2, R3, R4, R5, R6: a run with each of `-q`, `-v`, `--no-color`, `--no-input` and `--root .` exits 0 and prints the version alone on stdout.
- R7: `version -h` lists all seven flags.
- R8: `test_version_prints_the_version_alone`, unchanged.
