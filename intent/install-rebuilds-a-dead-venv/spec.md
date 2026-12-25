---
kind: spec
---
# Spec: A venv whose Python has gone is not rebuilt, and install reports success

## Requirements

### R1: When the environment's Python is missing, a run of `scripts/install` that can rebuild it leaves a working `asdlc`

Missing means `venv/bin/python` in the plugin's data folder names no file that can be run, as when the link there points at a Python that was removed. This holds when the version and commit wanted are the ones already installed, and when the repository cannot be asked for its commit but `uv` can still install. Working means that both the command the hooks call and the session's copy run. This is for a session start, a resume or a fork.

### R2: When the environment's Python is missing and cannot be rebuilt, `scripts/install` says why and exits 1

### R3: After `/clear`, `scripts/install restore` says that the environment's Python is missing and exits 1

`restore` fetches and installs nothing, so it cannot rebuild. Today it copies the broken environment and exits 0.

## Design

`plugins/asdlc/scripts/install` decides whether to install from the stamp and from `[ -x "$venv/bin/asdlc" ]`. That file is still there and can still be run when the Python it calls has gone, so nothing is rebuilt. `[ -x "$venv/bin/python" ]` follows the link and fails when its target is missing. The script already uses that test, inside the install step, to remove the environment and make it again.

- The condition that starts an install also starts one when `venv/bin/python` cannot be run. The step inside then removes the environment, makes it with `uv venv` and installs the package, as it does for a new one (R1). A failure of either already goes to `fail`, which says why and exits 1 (R2).
- The stamp already there is kept for an unreachable repository only when `venv/bin/python` can be run too. When it cannot, the install is from `ref` and the stamp written is the version alone, so it does not name a commit that was not installed. The next start that reaches the repository installs the commit `ref` names, as today.
- `restore` checks `venv/bin/python` as well as `venv/bin/asdlc`, and fails with a reason that names the missing Python and says to start a new session (R3).
- A working environment passes both tests, so it is not installed again.
- `tests/test_install.py` points the stand-in's `venv/bin/python` at a missing file, and checks that the next start rebuilds it, with the repository reachable and not; that it exits 1 with a reason when `uv` fails; and that `restore` exits 1.

Not chosen: running the Python at each start to see that it works. The intent is about a Python that is missing.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A working install of the wanted version is not rebuilt at each session start. | The design adds one test, which a working environment passes. A checkout is installed at every start today, and that does not change. |

## Open questions from intent

## Areas of concern

### C1: `merged-changes-reach-installs` rewrites the same script, and its design would keep this fault
- owner: Bruk Habtu

That spec is accepted and partly built. It gives each plugin folder its own environment and says that a folder with the marker `installed` and the command is not installed again. A dead Python passes that test. Its fallback also copies another folder's environment, which may hold a dead Python. Whichever of the two is built second has to apply R1 to R3 to the script as it then is. The design above is for the script on `main` today. Which is built first is open. Proposed: this one first, since it is small, and the other then carries the test of `venv/bin/python` into each place it asks whether an environment is there.
