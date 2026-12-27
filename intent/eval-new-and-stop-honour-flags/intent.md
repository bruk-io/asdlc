---
kind: intent
author: asdlc-loop
---
# Intent: eval new ignores --json, and task stop's guard denial ignores --json and -q

## Problem

Two commands ignore flags that every command is meant to take. This was found by reading `src/asdlc/cli.py`, and was not reproduced by running it.

- `asdlc eval new` prints the plain path whether or not `--json` is given.
- When the guard denies a branch, `asdlc task stop` prints the rulings to stdout, whatever `--json` or `-q` say. The repository's `CLAUDE.md` says diagnostics go to stderr.

Printing the rulings on stdout is what a test expects today: `test_a_denied_file_is_printed_and_nothing_is_pushed_or_merged` in `tests/test_task_stop.py`.

## Proposed outcome

- `asdlc eval new --json` prints its result as JSON.
- When the guard denies a branch, `asdlc task stop` puts nothing on stdout that is not its result.

## Affected users and systems

People and scripts that read the output of `asdlc eval new` and `asdlc task stop`.

## Constraints

- A denied branch is still not pushed, and the person is still told what was denied and why.
- Without `--json`, `asdlc eval new` still prints the path.

## Open questions

### Q1: Are the guard's rulings part of what `asdlc task stop` returns, so that they stay on stdout and follow `--json` and `-q`, or are they diagnostics that go to stderr?
