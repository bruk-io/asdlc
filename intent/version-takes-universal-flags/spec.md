---
kind: spec
---
# Spec: asdlc version rejects the flags every command is meant to take

## Requirements

### R1: `asdlc version --json` exits 0 and prints one JSON object whose `version` field is the version

The version is the one `asdlc version` prints with no flags.

### R2: `asdlc version -q` exits 0 and prints the version alone

### R3: `asdlc version -v` exits 0 and prints the version alone on stdout

### R4: `asdlc version --no-color` exits 0 and prints the version alone

### R5: `asdlc version --no-input` exits 0 and prints the version alone

### R6: `asdlc version --root .` exits 0 and prints the version alone

### R7: `asdlc version -h` lists `-h`, `--json`, `-q`, `-v`, `--no-color`, `--no-input` and `--root`

### R8: `asdlc version` with no flags exits 0 and prints the version alone

## Design

`show_version` in `src/asdlc/cli.py` is the one command that lacks the `universal` decorator, which gives every other command these flags. It takes the decorator, and with it the `Options` record. No flag is declared a second time.

The command renders through `output.single` in `src/asdlc/presentation/output.py`, as the commands that show one record do:

- The text and the identifier are both the version, which gives R2 and R8.
- The JSON document is an object with one field, `version`, built by a new function in `src/asdlc/presentation/data.py`, where the `--json` shapes are.
- With both `--json` and `-q`, it prints the version as a JSON string, as `output.single` does for any one record.

The version still comes from the installed package's metadata. The command reads no repository, so `--root` is accepted and nothing under it is read, and `-v` has no diagnostics to add.

`README.md` names the commands whose `--json` is one object, and `version` joins that list.

Tests: `tests/test_cli.py` already checks the run with no flags. It gains a run with each flag, one of `--json` and one of `-h`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| `asdlc version` with no flags still prints the version alone. | R8. The text that `output.single` renders is the version and nothing else. |

## Open questions from intent

## Areas of concern
