---
kind: task
step: 5
delivers: [R1, R3, R4]
depends: [01-read-merges, 02-changed-intents, 03-requirements-built, 04-stage-built]
size: 3
---
# Task: Read the merges in the command and say so in the README

## What to build

Plan step 5.

In `src/asdlc/cli.py`, add `_changed(options)`: it takes the repository and main from `_main`, reads `git.merges`, and calls `changed_intents` from `src/asdlc/domain/tasks.py`. With no repository that has a main it returns an empty set. For a `--root` below the top of its repository, the folder it passes is that root's `intent/`, worked out with `files.inside` as `_remote_library` does. Hand the result to `requirements` in `_requirements`, which `requirement list` and `requirement show` use, and to `intents` in `intent_list` and `intent_show`.

In `README.md`, where it says a requirement is built when every task that delivers it is done, add that an intent with no task has its requirements and its stage read as built once `change/<slug>` is merged into `main`, by a merge commit, with at least one file outside `intent/`.

Test it in `tests/test_cli.py` on a real repository with a small intent.

## Done when

- While `change/<slug>` is unmerged, `requirement list` gives `planned` for the small intent's planned requirements.
- After a `--no-ff` merge of it with a code file, `requirement list` and `requirement show` give `built`, and `intent list` and `intent show` give `built`.
- In this repository, `uv run asdlc requirement list` gives `built` for `remote-session-task-start.R1` to `R8`, and `uv run asdlc intent list` gives `built` for `remote-session-task-start`.
- `README.md` says what makes a small intent read as built.
- `just check` passes, and its output is in the pull request.
