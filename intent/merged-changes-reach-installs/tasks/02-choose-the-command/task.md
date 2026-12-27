---
kind: task
step: 2
delivers: []
size: 3
---
# Task: One script chooses which asdlc command to call

## What to build

Step 2 of `intent/merged-changes-reach-installs/plan.md`. Groundwork for task 04, which moves the command. Behaviour does not change, because nothing writes the new place yet.

- Add `plugins/asdlc/scripts/command` (new), a `sh` script that prints the path of the `asdlc` to call, from `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA`. In order: the folder's own, `${CLAUDE_PLUGIN_DATA}/asdlc/by/<folder name>-<sum>/venv/bin/asdlc`, where `<sum>` is the `cksum` of the plugin folder's full path; else the one whose `installed` marker, beside its `venv`, is newest under `asdlc/by/`; else `asdlc/venv/bin/asdlc`.
- It is the one place that works out the folder's name under `by/`, so it can also print that folder for `scripts/install` to use in task 04.
- `plugins/asdlc/scripts/run-gate`, and the commands in `plugins/asdlc/hooks/hooks.json` that name `asdlc/venv` (lint, grant and both revoke entries), call what it prints. With none of the three they say and do what they do today.
- `run-gate` passes the guard's push through the same script as a merge. On `main` a push is judged by the last command installed, and this keeps that. It does not answer the spec's C8, which is open.
- `tests/test_gate.py` runs `run-gate` with only `PATH` and `CLAUDE_PLUGIN_DATA`, so it has to set `CLAUDE_PLUGIN_ROOT` too.

## Done when

- A test shows the folder's own command chosen over a newer other one.
- A test shows that without one of its own, the newest marked one is chosen, and with none marked, `asdlc/venv`.
- `run-gate` and the lint, grant and both revoke entries call what `scripts/command` prints.
- With none of the three, a merge or push is still refused in a repository that uses asdlc, and each hook still says the command was not installed.
- `just check` passes.
