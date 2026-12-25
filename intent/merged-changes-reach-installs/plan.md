---
kind: plan
---
# Plan: An installed copy gets merged changes

## Files that change

- src/asdlc/domain/evals.py
- src/asdlc/cli.py
- tests/domain/test_evals.py (new)
- tests/test_eval_start.py
- plugins/asdlc/scripts/command (new)
- plugins/asdlc/scripts/install
- plugins/asdlc/scripts/run-gate
- plugins/asdlc/hooks/hooks.json
- plugins/asdlc/.claude-plugin/plugin.json
- tests/test_install.py
- tests/test_gate.py
- README.md
- CLAUDE.md

## Order of work

### Step 1: Record the commit or folder an eval run's plugin came from
- delivers: R5

`plugin_version` in `src/asdlc/domain/evals.py` reads `plugin.json`, which step 3 stops giving a version. Change it to take two strings, the plugin folder's name and a commit, and to return the commit when there is one and the name otherwise. In `src/asdlc/cli.py`, `eval start` treats the folder `_plugin` returns as in a checkout when there are `pyproject.toml` and `src/asdlc` two folders up, the test `plugins/asdlc/scripts/install` makes. It then passes `head` of that folder, from `src/asdlc/io/git.py`, and otherwise an empty commit.

Tests: a commit given and none, in `tests/domain/test_evals.py`. In `tests/test_eval_start.py`, the record holds the folder's name for a plugin outside a checkout and `HEAD` for one inside.

### Step 2: Put the choice of which command to call in one script

Groundwork for step 3, which moves the command. Behaviour does not change, because nothing writes the new place yet.

Add `plugins/asdlc/scripts/command`, a `sh` script that prints the path of the `asdlc` to call, from `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA`. In order: the folder's own, `asdlc/by/<folder name>-<sum>/venv/bin/asdlc`, where `<sum>` is the `cksum` of the plugin folder's full path; else the one whose `installed` marker is newest under `asdlc/by/`; else `asdlc/venv/bin/asdlc`. It is the one place that works out the folder's name under `by/`, so it can also print that folder for `scripts/install`.

`plugins/asdlc/scripts/run-gate` and the commands in `plugins/asdlc/hooks/hooks.json` that name `asdlc/venv` (lint, grant and both revoke entries) call what it prints. With none of the three they say and do what they do today. `run-gate` passes the guard's push through the same script as a merge: on `main` today a push is judged by the last command installed, and this keeps that. It is not an answer to C8.

`tests/test_gate.py` runs `run-gate` with only `PATH` and `CLAUDE_PLUGIN_DATA`, so it has to set `CLAUDE_PLUGIN_ROOT` too. It shows the folder's own command chosen over a newer other one, then the newest marked one, then `asdlc/venv`.

### Step 3: Install each folder's own commit, and remove the version
- delivers: R1, R2, R3, R4, R6, R7, R8

One pull request: the script on `main` fails in a folder with no version, and the new script fails in a folder named for a version.

- `plugins/asdlc/scripts/install`: outside a checkout, the commit is the plugin folder's name cut at the first `-`, accepted when it is 12 or more hex digits, and the source is `git+https://github.com/bruk-io/asdlc@<commit>`. A folder that names no commit installs nothing and says why. Remove `git ls-remote`, `ref` and the version stamp. The environment is the folder's own, with the marker `installed` written after a successful install. A folder with the marker and the command is not installed again, except in a checkout, which is installed every time. The one lock for the data folder stays.
- In the same script, when the install fails and the folder has no command of its own, copy the environment with the newest marker, or else `asdlc/venv`, into the folder's place with no marker, put it on `PATH` as usual, and exit 0 with a `systemMessage` that says which command is in use. With nothing to copy, fail as today.
- Also there: touch the folder's directory under `by/` at each session start, remove one untouched for 30 days, and have `restore` copy the environment `scripts/command` gives. On a resume the script runs `hook run revoke` itself once the command is in place, and the separate `resume` entry leaves `plugins/asdlc/hooks/hooks.json`. Rewrite the header comment.
- Remove `version` from `plugins/asdlc/.claude-plugin/plugin.json`, and test in `tests/test_install.py` that neither it nor the entry in `.claude-plugin/marketplace.json` names one.
- `tests/test_install.py`: replace the `git` stand-in and the tests that rest on `ls-remote` or the stamp with tests of the behaviour above, using the stand-in `uv`.
- `README.md`: under "Install", how to get changes, how to tell a copy's commit, how to recover from a bad one with the terminal commands that update, disable and uninstall the plugin, and that with auto-update on each merge to `main` changes shell hooks that run on the user's machine. Replace the sentence that says the command is fetched again when the version changes.
- `CLAUDE.md`: replace "once for each version of `plugin.json`" in the sentence about the install.

The spec's C6 proposes trying the untried behaviour before the plan. It has not been tried. Try it before this step is built, and change the spec first when an answer is not the one its design assumes.

## Risks

- Step 3 is the riskiest. A fault in the install, `scripts/command` or `run-gate` can refuse merges and pushes in every updated copy, and with no version every merge to `main` is offered to them (C1).
- C6: if the folder is named for the last commit that changed `plugins/asdlc/`, a change to `src/` alone reaches nobody and R1 fails.
- C8: the plan keeps the last installed command judging a push. The open intent `old-install-judges-push` asks for a push not to be allowed by an older command, and whoever builds it changes `run-gate` again.
- C4 and C7: after a failed install or a `/reload-plugins`, hooks and command are from different commits. Only the first is said to the session.
- C2 and C5: with auto-update off nothing tells a user of a change, and nothing gives a version to compare. `README.md` only documents it.
- C3: a pinned entry in the knowhere marketplace gets nothing from this work.
- Sessions still running the old script keep writing `asdlc/venv`. New copies only read it.

## Proof

- R1: once step 3 is on `main`, a person updates an installed copy and reads its install path, then does the same after a later merge that changes only `src/`, and sees a new folder each time.
- R2: `tests/test_install.py`: a folder named for 12 hex digits, with and without `-<hash>`, installs that commit; a second start installs nothing; a folder that names no commit exits 1 and says why.
- R3: `tests/test_install.py`: installing a second folder, including one of the same name at another path, leaves the first one's command unchanged.
- R4: `tests/test_install.py`: a failed install with an earlier environment, under `by/` or in `asdlc/venv`, exits 0, prints a `systemMessage`, puts it first on `PATH` and is tried again at the next start; with none it exits 1.
- R5: `tests/domain/test_evals.py` and `tests/test_eval_start.py`.
- R6: the new test in `tests/test_install.py`, run by `just check`.
- R7: a person reads `README.md`.
- R8: `tests/test_gate.py`: with no command in the folder's place, a merge is judged by the newest marked one, and `scripts/command` gives it to the grant and revoke hooks.
