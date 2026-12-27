---
kind: task
step: 1
delivers: [R5]
size: 2
---
# Task: An eval run records the commit or folder of its plugin

## What to build

Step 1 of `intent/merged-changes-reach-installs/plan.md`. `asdlc eval start` records the version it reads from the plugin's `plugin.json`, and a later task (04) removes that version.

- Change `plugin_version` in `src/asdlc/domain/evals.py` to take two strings, the plugin folder's name and a commit, and to return the commit when there is one and the name otherwise.
- In `src/asdlc/cli.py`, `eval start` treats the folder `_plugin` returns as in a checkout when there are `pyproject.toml` and `src/asdlc` two folders up, the test `plugins/asdlc/scripts/install` makes. It then passes `head` of that folder, from `src/asdlc/io/git.py`, and otherwise an empty commit. It no longer reads `plugin.json` for the version.

## Done when

- A unit test in `tests/domain/test_evals.py` (new) covers a commit given and none.
- `tests/test_eval_start.py` shows the record holding the folder's name for a plugin outside a checkout, and `HEAD` for one inside.
- `just check` passes.
