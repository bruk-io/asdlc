---
kind: task
step: 4
delivers: [R1, R2, R3, R4, R6, R7, R8]
depends: [01-record-the-commit, 02-choose-the-command, 03-try-the-behaviour]
size: 8
---
# Task: An installed copy installs its own commit and names no version

## What to build

Step 4 of `intent/merged-changes-reach-installs/plan.md`, with the Design section of `spec.md` beside it. Read task 03's record, `docs/plugin-update.md`, first. It is one pull request: the script on `main` fails in a folder with no version, and the new script fails in a folder named for a version.

The first commit is a plan of its own, started with `asdlc plan new merged-changes-reach-installs/04-install-the-folders-commit`. It talks through the risk that a fault in the install, `scripts/command` or `run-gate` refuses merges and pushes in every updated copy, and that with no version every merge to `main` is offered to them (C1). Size 8 because one script changes its source, its place, its fallback, its cleanup and the resume revoke together.

- `plugins/asdlc/scripts/install`: outside a checkout, the commit is the plugin folder's name cut at the first `-`, accepted when it is 12 or more hex digits, and the source is `git+https://github.com/bruk-io/asdlc@<commit>`. A folder that names no commit installs nothing and says why. Remove `git ls-remote`, `ref` and the version stamp. The environment is the folder's own (`scripts/command` gives the folder), with the marker `installed` written after a successful install. A folder with the marker and the command is not installed again, except in a checkout, which is installed every time. The `uv` check at the top goes: a missing `uv` is a failed install, and a folder that needs no install does not ask for it. The one lock for the data folder stays.
- In the same script, when the install fails and the folder has no `installed` marker, copy the environment with the newest marker, or else `asdlc/venv`, into the folder's place with no marker, replacing what is there. Put it on `PATH` as usual, and exit 0 with a `systemMessage` that says which command is in use. The test is the marker and not the command, so that the next start that fails takes the same path. A folder that has the marker is installed again only in a checkout, and when that fails it keeps its own environment, put on `PATH` with the same message. With nothing to copy, fail as today, and without `uv` say that it is not installed.
- There too: touch the folder's directory under `by/` at each session start, and have `restore` copy the environment `scripts/command` gives. Once this folder's command is in place, and not before, remove each directory under `by/` untouched for 30 days, except the one with the newest marker. Rewrite the header comment.
- The separate `resume` entry leaves `plugins/asdlc/hooks/hooks.json`. The script runs `hook run revoke` itself when the `source` in its input is `resume`, passing that input on. It runs after the command is in place, and also on every path that fails (such as a lock held for two minutes, a failed copy to `TMPDIR` or a missing `uv`), with the command `scripts/command` gives. When it gives none, the script says that a grant was not removed, as the entry does today.
- Remove `version` from `plugins/asdlc/.claude-plugin/plugin.json`.
- `tests/test_install.py`: replace the `git` stand-in and the tests that rest on `ls-remote` or the stamp with tests of the behaviour above, using the stand-in `uv`.
- `README.md`, under "Install": how to get changes, how to tell a copy's commit, how to recover from a bad one with the terminal commands that update, disable and uninstall the plugin, and that with auto-update on each merge to `main` changes shell hooks that run on the user's machine. Replace the sentence that says the command is fetched again when the version changes.
- `CLAUDE.md`: replace "once for each version of `plugin.json`" in the sentence about the install.

The spec's areas of concern are the owner's and this task does not settle them. C1 holds whether only a release should ship, and whether `main` has to require a pull request before this is built. C8, whether a command older than the plugin may judge a push, is also open. Ask the owner where C1 stands before building.

After the merge, the plan's proof of R1 is a person updating an installed copy and reading its install path, then doing the same after a later merge that changes only `src/`, and seeing a new folder each time.

## Done when

- The task's own `plan.md` is the first commit and talks through the risk above.
- `tests/test_install.py` shows a folder named for 12 hex digits, with and without `-<hash>`, installs that commit, a second start installs nothing, and a folder that names no commit exits 1 and says why.
- It shows installing a second folder, including one of the same name at another path, leaves the first one's command unchanged.
- It shows a failed install with an earlier environment, under `by/` or in `asdlc/venv`, exits 0, prints a `systemMessage` and puts it first on `PATH`, and so does a second failed start after it. The same holds with `uv` missing. With nothing to copy it exits 1.
- It shows a marked folder outside a checkout starts without `uv` and says nothing.
- It shows a start whose `source` is `resume` calls `hook run revoke` with its input, both when the install succeeds and when it fails with an earlier command there, and a start whose `source` is `startup` does not.
- It shows neither `plugin.json` nor the entry in `.claude-plugin/marketplace.json` names a version.
- `tests/test_gate.py` shows that with no command in the folder's place a merge is judged by the newest marked one, and that `scripts/command` gives it to the grant and revoke hooks.
- A person has read `README.md` and found each thing R7 asks for.
- `just check` passes.
