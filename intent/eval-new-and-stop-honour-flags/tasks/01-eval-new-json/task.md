---
kind: task
step: 1
delivers: [R1, R2]
size: 2
---
# Task: `asdlc eval new` follows `--json`

## What to build

This is step 1 of the intent's `plan.md`. `asdlc eval new` prints the plain path of the case it wrote whether or not `--json` is given.

In `src/asdlc/cli.py`, `eval_new` ends by printing that path with `click.echo`. Print `json.dumps(path)` when `options.json` is set and the plain path otherwise, as `_start` does for the path of a new document. `json` is already imported there. `-q` changes nothing. The answer is one JSON string and not an object, so that commands which write one file answer in one shape. Nothing changes in `domain`.

In `tests/test_cli.py`, cover `--json` beside `test_eval_new_writes_a_case_from_a_merged_pull_request`, which builds a merged pull request with the `remote` and `gh` fixtures. Cover the plain path with no flag and with `-q`. A case is written once and a second run for the same name is refused, so each run needs a name or a repository of its own.

## Done when

- With `--json`, the standard output of `asdlc eval new`, read with `json.loads`, is the path of the case it wrote, such as `.asdlc/evals/fix-a.toml`, and standard output holds nothing else.
- With no flag, standard output is the plain path.
- With `-q`, standard output is the plain path.
- `tests/test_cli.py` has a test for each of those three.
- `just check` exits 0.
