---
kind: spec
---
# Spec: eval new ignores --json, and task stop's guard denial ignores --json and -q

## Requirements

### R1: `asdlc eval new --json` prints the path of the case it wrote as JSON

Standard output is one JSON string holding the path, such as `".asdlc/evals/fix-a.toml"`, and nothing else.

### R2: Without `--json`, `asdlc eval new` prints the plain path

This is what it does today, with `-q` or without.

### R3: When the guard denies a branch, `asdlc task stop --json` puts nothing but JSON on stdout

An empty stdout meets this. Which of the two it is depends on Q1.

### R4: When the guard denies a branch, `asdlc task stop -q` puts no line on stdout but a denied file's path

An empty stdout meets this. Which of the two it is depends on Q1.

### R5: When the guard denies a branch, `asdlc task stop` says which files were denied and why, with any flags

On stdout or on stderr, each denied file's path and the guard's reason for it can be read, with `--json`, with `-q` and with neither.

### R6: When the guard denies a branch, `asdlc task stop` does not push it, and exits 1

This is what it does today.

## Design

Both changes are in `src/asdlc/cli.py`. Neither adds a decision, so nothing changes in `domain`.

`eval_new` ends with `click.echo(path)`. It prints `json.dumps(path)` when `options.json` is set, as `_start` there does for the path of a new document. A JSON string is chosen over an object so that commands which write one file answer in one shape.

`_guarded` prints each denied ruling with `click.echo(text.ruling_line(ruling))`, which reads neither flag, and then fails through `_fail`, whose message on stderr names the branch and no file. Where the rulings go is Q1, and it is not decided here:

- If they are part of the result, `_guarded` renders them as `branch_check` does, with `output.listing`, `text.ruling_line` and `data.ruling`. Under `-q` stdout then holds paths alone, so the reasons also have to go to stderr for R5.
- If they are diagnostics, `_guarded` writes each ruling line to stderr, and stdout is empty.

Either way the change is to the denial alone. The files a merge leaves in conflict are printed by `_conflicts`, which already reads both flags, and stay as they are.

Tests of whole commands go in `tests/test_cli.py` for `eval new` and in `tests/test_task_stop.py` for the denial. `test_a_denied_file_is_printed_and_nothing_is_pushed_or_merged` expects the plain ruling on stdout. It stays as it is if the rulings are part of the result. If they are diagnostics, what it expects moves to stderr, and it goes on checking that the file is named and that nothing is pushed or merged.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A denied branch is still not pushed, and the person is still told what was denied and why. | R5 and R6 |
| Without `--json`, `asdlc eval new` still prints the path. | R2 |

## Open questions from intent

### Q1: Are the guard's rulings part of what `asdlc task stop` returns, so that they stay on stdout and follow `--json` and `-q`, or are they diagnostics that go to stderr?
- answer: carried

Carried to C1. The intent and the code do not settle it.

## Areas of concern

### C1: Which stream the guard's rulings belong on is not decided
- owner: asdlc-loop

The code and the documents point both ways. `asdlc branch check` returns the same rulings as its result on stdout, and a test of `task stop` expects them there. `CLAUDE.md` says diagnostics go to stderr, and `task stop`'s own result is a pull request's link and a word, which a denial does not produce.

Until it is decided, the intent's outcome that stdout holds nothing but the result cannot be checked for a denial with no flag. R3 and R4 hold under either answer.

The proposal is to treat them as diagnostics and write them to stderr: a denial ends the command with no result, as its other refusals do.
