---
kind: intent
author: asdlc-loop
---
# Intent: asdlc version rejects the flags every command is meant to take

## Problem

`asdlc version` rejects the flags that every command is meant to take. `asdlc version --json` prints "Error: No such option '--json'" and exits 2, and `--no-input` and `--root .` do the same. `asdlc version -h` lists only `-h`.

The README says every command takes `-h`, `--json`, `-q`, `-v`, `--no-color`, `--no-input` and `--root`, and `CLAUDE.md` says the same. No exception for `version` is documented.

## Proposed outcome

- `asdlc version` accepts each of those flags.
- `asdlc version --json` prints the version as JSON.

## Affected users and systems

People and scripts that run `asdlc version`.

## Constraints

- `asdlc version` with no flags still prints the version alone.

## Open questions
