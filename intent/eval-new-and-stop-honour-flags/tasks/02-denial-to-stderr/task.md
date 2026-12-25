---
kind: task
step: 2
delivers: [R3, R4, R5, R6]
size: 2
---
# Task: A denied `asdlc task stop` writes the rulings to stderr

## What to build

This is step 2 of the intent's `plan.md`. When the guard denies a branch, `asdlc task stop` prints the rulings to standard output, whatever `--json` or `-q` say. They are diagnostics and go to standard error. That is the choice recorded as C1 in the intent's `spec.md`, which an agent made in the owner's place.

In `src/asdlc/cli.py`, `_guarded` prints each denied ruling with `click.echo(text.ruling_line(ruling))`. Add `err=True`. Leave the `_fail` after it as it is: it names the branch on standard error and exits 1. Leave `_conflicts` and `asdlc branch check` as they are: their output is their result and stays on standard output. `_guarded` has one caller, `task_stop`, so no other command changes.

In `tests/test_task_stop.py`, change `test_a_denied_file_is_printed_and_nothing_is_pushed_or_merged` to run with no flag, with `--json` and with `-q`, through the `stop(root, *flags)` helper. It expects the ruling on standard output today, so what it expects moves to standard error. It goes on checking that the file is named and that nothing is pushed, merged or commented.

## Done when

- A denied `asdlc task stop` writes nothing to standard output, with no flag, with `--json` and with `-q`.
- With each of the three, standard error holds the ruling line for `intent/claims/spec.md` with its reason.
- With each of the three, the exit code is 1, and the remote's branch, the local head and the pull request's comments are unchanged.
- `tests/test_task_stop.py` checks all three.
- The standard output of `asdlc branch check` and of a merge left in conflict is unchanged.
- `just check` exits 0.
