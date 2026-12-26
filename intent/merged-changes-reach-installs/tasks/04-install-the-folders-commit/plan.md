---
kind: plan
---
# Plan: An installed copy installs its own commit and names no version

## Files that change

- plugins/asdlc/scripts/install
- plugins/asdlc/hooks/hooks.json
- plugins/asdlc/.claude-plugin/plugin.json
- tests/test_install.py
- tests/test_gate.py
- README.md
- CLAUDE.md

`plugins/asdlc/scripts/command` and `plugins/asdlc/scripts/run-gate` do not change. `docs/plugin-update.md` has all four trials agreeing with the spec, so the design stands.

## Order of work

### Step 1: Install the folder's own commit
- delivers: R2, R3

In `scripts/install`, outside a checkout, take the commit from the folder's name, cut at the first `-`, when it is 12 or more hex digits. A folder that names none installs nothing and says why. The environment is `$(scripts/command folder)/venv`, and `installed` is written beside it after a successful install. `ref`, `git ls-remote`, the stamp and the `uv` check at the top go. The lock stays one for the data folder. A marked folder outside a checkout with a runnable command and Python is left as it is.

A marked folder outside a checkout whose Python has gone has a command that cannot run. The task says both that a folder with "the marker and the command" is not installed again and that a marked one is installed again only in a checkout. This plan reads "the command" as one that can run: the script removes that folder's marker and installs it as an unmarked one. Read the other way, the folder stays broken until the plugin is updated.

### Step 2: Fall back, and keep what a fallback needs
- delivers: R4, R8

When an install fails in an unmarked folder, the source is what `scripts/command` prints with `CLAUDE_PLUGIN_ROOT` empty: the newest marked environment, or else `asdlc/venv`. So the choice stays in one place and `scripts/command` is untouched. The source must have a runnable command and Python. It is copied to a temporary name beside the folder's `venv` and renamed into place, so an interrupted copy leaves no half-written command for `run-gate` to call. No marker is written. The script exits 0 with a `systemMessage` naming the environment in use. A checkout that is marked and fails keeps its own environment, with the same message. With nothing to copy it fails as today.

Each start, `restore` too, touches the folder's directory under `by/`. `restore` copies the environment `scripts/command` gives. Only after this folder's command is in place are directories under `by/` untouched for 30 days removed, never the one with the newest marker.

### Step 3: Move the resume revoke into the script
- delivers: R8

The `resume` entry leaves `hooks.json`. When the input's `source` is `resume`, the script passes the input to `hook run revoke` once the command is in place, and on every failing path, with the command `scripts/command` gives. With none it says a grant was not removed. The revoke's output goes to stderr, so it cannot mix with the `systemMessage`. A revoke that fails makes the script exit 1 and say a grant was not removed.

### Step 4: Name no version, test it and say it
- delivers: R1, R6, R7

Remove `version` from `plugin.json`. In `tests/test_install.py`, the `git` stand-in and the `ls-remote` and stamp tests give way to tests of each "Done when" line, with the stand-in `uv`. In `tests/test_gate.py`, `SessionStart revoke` leaves the list of hooks that run `asdlc` themselves, because the entry is gone. What that test showed for it, that the chosen command is called and that no command is reported, is shown in `tests/test_install.py`. `README.md` gets what R7 lists, and the sentence in `CLAUDE.md` changes.

## Risks

- A fault in `scripts/install` alone does not by itself refuse merges in a copy that has an earlier environment: `scripts/command` still finds it for `run-gate`. A copy with none, which is every first install, has every merge and push refused. Step 2 is the riskiest, because it writes the command that `run-gate` then trusts.
- The revoke now depends on the script reaching its end. If Claude Code stops it at its 300 second timeout, say on a `uv` that hangs, the grant stays, which the separate entry did not allow. The design accepts this to avoid the race. Running the revoke with an earlier command before the install as well would close it, and is not in this plan.
- With no version every merge to `main` is offered to installed copies (C1). `main` requires the `check` job and no pull request, and #150, which proposed an intent for that, was closed without merging. Merging this task's pull request with code in it settles C1 in practice for copies that update.
- C4, C7 and C8 are as the spec leaves them: a fallback or a reload runs an older command, and that command still judges a push.

## Proof

- R1: after the merge, a person updates an installed copy and reads its install path, then does so again after a merge that changes only `src/`.
- R2, R3, R4: `tests/test_install.py`, as the task's "Done when" lists, plus the marked folder whose Python has gone.
- R6: the test in `tests/test_install.py` that neither `plugin.json` nor the marketplace entry names a version.
- R7: a person reads `README.md`.
- R8: `tests/test_gate.py` for the gate and the grant and revoke hooks, and `tests/test_install.py` for the resume revoke.
- `just check` passes.
