---
kind: task
step: 1
delivers: [R1]
size: 2
---
# Task: Turn automatic maintenance off in a copy

## What to build

This is step 1 of the plan, and delivers R1.

`asdlc eval start` makes its copies of the repository with `make_copy` in `src/asdlc/io/evals.py`. Git starts `maintenance run --auto`, detached, after some commands. `_environment` in the same file drops `GIT_CONFIG_COUNT` and `GIT_CONFIG_PARAMETERS`, so an environment variable does not reach the git commands that make a copy.

In `make_copy`, add `("config", "maintenance.auto", "false")` and `("config", "gc.auto", "0")` to `steps`, straight after `init` and before `fetch`. The settings are written to the copy's `.git/config`, which `copy_folder` and `restore_git` carry to the other copies.

In `tests/io/test_eval_runs.py`, add a test that points `GIT_CONFIG_GLOBAL` at a file setting `maintenance.auto = true` and `gc.auto = 1`, and `GIT_TRACE2_EVENT` at a file, then calls `make_copy`.

## Done when

- `make_copy` sets `maintenance.auto` to `false` and `gc.auto` to `0` in the copy's own configuration after `git init` and before the fetch.
- With global settings `maintenance.auto = true` and `gc.auto = 1`, no `child_start` event in the trace of a `make_copy` call has `maintenance` or `gc` in its `argv`, and a test shows it.
- `just check` passes.
