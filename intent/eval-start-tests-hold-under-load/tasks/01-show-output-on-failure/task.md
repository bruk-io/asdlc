---
kind: task
step: 1
delivers: [R1, R3]
size: 2
---
# Task: A failing eval start test shows what the command printed

## What to build

Step 1 of the plan. All in `tests/test_eval_start.py`. Nothing under `src/` changes, and no assertion that is there changes.

In the `replay` fixture, `start_eval` keeps the result of `CliRunner().invoke` and, before it returns it:

- prints `result.stdout` and `result.stderr`;
- when `result.exception` is set and is not a `SystemExit`, also prints the exception and its traceback from `result.exc_info`, with `traceback.print_exception`. A `SystemExit` is what `CliRunner` keeps for every exit status but 0, so it is not a crash.

Print to stdout, the traceback too: `traceback.print_exception` writes to stderr unless told otherwise. pytest shows what a test printed only when the test fails.

Add two tests to the same file, which call `start_eval` and then read what it printed with `capsys.readouterr()`:

- a run that fails, such as `made("true")`: the output holds `result.stdout`, with the reason `exited 1`, and `result.stderr`, and no `Traceback`;
- a command that crashes: `monkeypatch` `asdlc.cli._replay` to raise a `RuntimeError` with a message of its own. The output holds `Traceback`, `RuntimeError` and that message.

A test that runs the command as a process of its own, not through `start_eval`, is not covered.

## Done when

- A test shows that for a run that fails, what `start_eval` printed holds the command's stdout with the reason, and its stderr, and no `Traceback`.
- A test shows that for a command that crashes, what `start_eval` printed also holds the exception and its traceback.
- No file under `src/` changes.
- No assertion in `tests/test_eval_start.py` is removed or accepts more, and no test in any file is skipped, marked as expected to fail or run again after a failure.
- `just check` exits 0.
