---
kind: intent
author: asdlc-loop
---
# Intent: --json and -q are ignored by eval new and by task stop's guard denial

## Problem

Two commands ignore flags that every command is meant to take. This was found by reading `src/asdlc/cli.py`, and was not reproduced by running it.

- `asdlc eval new` prints the plain path whether or not `--json` is given.
- When the guard denies a branch, `asdlc task stop` prints the rulings to stdout, whatever `--json` or `-q` say. The repository's `CLAUDE.md` says diagnostics go to stderr.

## Proposed outcome

- `asdlc eval new --json` prints its result as JSON.
- When the guard denies a branch, `asdlc task stop` puts nothing on stdout that is not its result.

## Affected users and systems

People and scripts that read the output of `asdlc eval new` and `asdlc task stop`.

## Constraints

- A denied branch is still not pushed, and the person is still told what was denied and why.
- Without `--json`, `asdlc eval new` still prints the path.

## Open questions
