---
kind: task
step: 4
delivers: [R1, R2, R5, R8, R9]
size: 3
---
# Task: Read the remote, refspecs and options of each push on a line

## What to build

The first of three parts of step 4 of `intent/guard-judges-what-is-pushed/plan.md`: reading the words of a push. It changes no verdict.

It builds on the one reading of a line's pushes that `push-behind-shell-syntax-seen`, `guard-ignores-cd` and `commit-and-push-judged` leave in `src/asdlc/domain/shell.py` (the spec's C5 decides that order). Check that their work is on `main` before starting, and check the names there.

- In `src/asdlc/domain/shell.py`, have the push reading give each push's words after `push`, beside its folder.
- Move the split of those words into options and the rest, now in `_push_moves` in `src/asdlc/domain/merge.py` with `_PUSH_VALUES`, to `shell.py`, and have both use it.
- Read from the rest the remote (or `--repo`) and the refspecs, `+` and `tag <name>` among them, and `--delete`, `-d`, `--tags`, `--all`, `--branches` and `--mirror`. `--dry-run` and `-n` change nothing in this reading, though the merge gate takes them to do nothing.

Only the reading of options is shared with the merge gate, and no more.

## Done when

- The push reading gives each push's words after `push` beside its folder.
- The split of options from the rest is in `src/asdlc/domain/shell.py`, `_push_moves` uses it, and `tests/domain/test_merge.py` passes unchanged.
- `tests/domain/test_shell.py` covers the remote and `--repo`, plain refspecs, `+`, `tag <name>`, `--delete`, `-d`, `--tags`, `--all`, `--branches`, `--mirror`, an option that takes a value, and `--dry-run`.
- No verdict of the guard hook or the merge gate changes.
