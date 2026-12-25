---
kind: plan
---
# Plan: eval new ignores --json, and task stop's guard denial ignores --json and -q

## Files that change

- src/asdlc/cli.py
- tests/test_cli.py
- tests/test_task_stop.py

## Order of work

### Step 1: `asdlc eval new` follows `--json`
- delivers: R1, R2

In `src/asdlc/cli.py`, `eval_new` ends by printing the path of the case it wrote with `click.echo`. Print `json.dumps(path)` when `options.json` is set and the plain path otherwise, as `_start` does for the path of a new document. `json` is already imported there. `-q` changes nothing.

In `tests/test_cli.py`, cover `--json` beside `test_eval_new_writes_a_case_from_a_merged_pull_request`, which builds a merged pull request with the `remote` and `gh` fixtures. Standard output, read with `json.loads`, is the string `.asdlc/evals/fix-a.toml`. Cover the plain path with no flag and with `-q`. A case is written once and a second run for the same name is refused, so each run needs a name or a repository of its own.

### Step 2: a denied `asdlc task stop` writes the rulings to stderr
- delivers: R3, R4, R5, R6

In `src/asdlc/cli.py`, `_guarded` prints each denied ruling with `click.echo(text.ruling_line(ruling))`. Add `err=True`. Leave the `_fail` after it as it is: it names the branch on stderr and exits 1. Leave `_conflicts` and `asdlc branch check` as they are: their output is their result and stays on stdout. `_guarded` has one caller, `task_stop`, so no other command changes.

In `tests/test_task_stop.py`, change `test_a_denied_file_is_printed_and_nothing_is_pushed_or_merged` to run with no flag, with `--json` and with `-q`, through the `stop(root, *flags)` helper. In each, check that the exit code is 1, that `done.stdout` is empty, that `done.stderr` holds the ruling line for `intent/claims/spec.md` with its reason, and that nothing is pushed, merged or commented, as the test checks today.

## Risks

- A script that reads the rulings from the standard output of `task stop` finds nothing there and has to read stderr. This is the choice C1 records.
- C1 was decided by an agent in the owner's place. If the owner decides the rulings are part of the result instead, R3 and R4 in the spec change, and step 2 with them.
- Step 2 is the riskier step, because it changes what an existing test expects. The test goes on checking that the file is named and that nothing is pushed or merged.

## Proof

- R1: the `--json` test of `eval new` in `tests/test_cli.py`: standard output is one JSON string holding the path, and nothing else.
- R2: the tests of `eval new` with no flag and with `-q` in `tests/test_cli.py`: standard output is the plain path.
- R3: the denial test in `tests/test_task_stop.py`, with `--json` and with no flag: standard output is empty.
- R4: the same test with `-q`: standard output is empty.
- R5: the same test, with each of the three: stderr holds the denied file's path and the guard's reason.
- R6: the same test: exit code 1, and the remote's branch, the local head and the comments are unchanged.
- All of them: `just check` exits 0.
