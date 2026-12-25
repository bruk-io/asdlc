---
kind: spec
---
# Spec: An installed copy gets merged changes

## Requirements

### R1: A commit merged to `main` is offered to an installed copy as an update

This is for an entry that is not pinned to a commit. Neither `plugin.json` nor the marketplace entry names a version, so Claude Code takes the commit as the version. It holds for a commit that changes only `src/` as well as one that changes the plugin's folder.

### R2: An installed copy's command is installed from the commit its plugin folder is named for

It does not read where `main` is. A folder outside a checkout that names no commit installs nothing and says why. R4 covers an install that fails.

### R3: Each plugin folder has its own command, which no other folder's install replaces

### R4: A session that cannot install its folder's command uses the last one installed, and says so

The session is told that the command is from another commit, so a fix to a hook may not apply. The install is tried again at the next session start.

### R5: An eval run records the commit of a checkout, and otherwise the plugin folder's name

### R6: A test fails when `plugin.json` or the marketplace entry names a version

### R7: The README says how to get changes, how to tell a copy's commit, and how to recover from a bad one

It says that with auto-update on, each merge to `main` changes shell hooks that run on the user's machine. It gives the terminal commands that update, disable and uninstall the plugin when a broken hook stops the session.

### R8: A plugin folder with no command uses the last one installed

This is so after `/reload-plugins`, until the next session start. Merges are judged with that command, and a grant is still recorded and removed. The session is not told (C7). Neither this nor R4 says whether that command may judge a push (C8).

## Design

With no `version` in the manifest or the entry, Claude Code takes a plugin's version from its source and names the cache folder for it. For a `git-subdir` source that is 12 characters of the commit and a hash of the subdirectory path. For a relative path inside a Git-hosted marketplace, as in this repository's, the reference says "the commit SHA of the installed directory" (https://code.claude.com/docs/en/plugins/loading.md). Neither case has been tried (C6).

- `plugins/asdlc/scripts/install` takes the folder's name, cuts it at the first `-`, and accepts 12 or more hex digits as the commit. It installs `git+https://github.com/bruk-io/asdlc@<commit>`. `git ls-remote`, `ref` and the version stamp are removed.
- The environment is `${CLAUDE_PLUGIN_DATA}/asdlc/by/<folder name>-<sum>/venv`, where `<sum>` is the `cksum` of the plugin folder's full path. The name alone is not enough: the plugin's folder in every checkout and worktree of this repository is named `asdlc`, and they can share a data folder. A marker file `installed` is beside the environment, written after a successful install. A folder with the marker and the command is not installed again, so it needs no network, unless it is a checkout. The lock stays one for the data folder.
- `plugins/asdlc/scripts/command` (new) gives the command to call: the folder's own, or else the one with the newest marker, or else the old `asdlc/venv`. `plugins/asdlc/scripts/run-gate`, for merges, and the commands in `plugins/asdlc/hooks/hooks.json` call what it gives, and `restore` copies that environment. With none of the three they fail as today. What `run-gate` does with a push when the folder has no command of its own is not designed here (C8).
- Claude Code runs matching hooks in parallel, so on a resume the revoke hook can run while the folder's environment is half built. `scripts/install` runs the revoke itself on a resume, after the command is in place, and the separate `resume` entry in `hooks.json` goes.
- When the install fails and the folder has no command of its own, the script copies the environment with the newest marker, or else the old `asdlc/venv`, into this folder's place without a marker. It puts the folder's command on `PATH` as usual, and exits 0 with a `systemMessage` that says which command is in use. With nothing to copy it fails as today.
- A folder's directory under `by/` is touched at each session start. One untouched for 30 days is removed.
- A checkout (a `pyproject.toml` and `src/asdlc` two folders up) is installed every time, as today.
- `plugin_version` in `src/asdlc/domain/evals.py`, called from `src/asdlc/cli.py`, gives the checkout's `HEAD`, or else the folder's name as it is. So a copy installed under a version still records that version.
- `version` leaves `plugins/asdlc/.claude-plugin/plugin.json`. `.claude-plugin/marketplace.json` names none today. `tests/test_install.py` and `README.md` change to match, and so does the sentence in `CLAUDE.md` that says the command is installed once for each version.

Not chosen: keeping the version and having the guard require a bump. It would not ship every commit, but it leaves the command following `main` unless the install changes too, and it keeps the hand edit that was missed.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| An older `asdlc` elsewhere on `PATH` does not win over the plugin's (`capture-intent.R12`). That holds today. R12's title, that a session runs the one its plugin shipped, did not hold on the machine read: the command came from another commit. | The plugin's copy still goes first on `PATH`, including the earlier one of R4. R2 makes it the folder's own commit, except under R4 (C4). After a reload, `PATH` keeps the session's earlier copy (C7). |
| When `asdlc` is missing or fails, a push in a repository that uses asdlc is refused (`unaccepted-work-on-main.R11`). | `run-gate` refuses as today when there is no command to call, or the one it calls fails. With its own folder's command (R3) nothing changes. Whether an older one may judge a push is not decided here (C8). |
| A session that cannot reach the repository keeps an `asdlc` that is already installed. | R4, and the marker: a folder already installed needs no network. |
| Each eval run is recorded with the plugin version it ran. | R5. For an installed copy, what is recorded is the folder's name, which stands where the version did. |

## Open questions from intent

### Q1: Is every merge to `main` meant for installed copies, or only what a person releases?
- answer: carried

To C1. The design assumes every merge.

### Q2: Does an installed copy get changes with nothing done by its user, or when the user asks?
- answer: carried

To C2. The design assumes the user asks, or turns auto-update on.

### Q3: Which marketplaces have to deliver them: this repository's, knowhere's, or both?
- answer: carried

To C3.

### Q4: Does anything need a version that a person can read and compare?
- answer: carried

To C5. The design assumes a commit is enough.

## Areas of concern

### C1: Every merge ships, including a bad one and one that did not come through a pull request
- owner: Bruk Habtu

The rules on `main` require the `check` job and no pull request, so a commit that passed it on a branch can be pushed there outside Claude Code's hooks. The open pull request #150 proposes an intent for that. Whether only a release should ship, and whether a pull request has to be required on `main` before this is built, are both open. A bad merge is undone by reverting on `main` and updating each copy.

### C2: With auto-update off, nothing tells a user there is a change
- owner: Bruk Habtu

R7 only documents it. Claude Code leaves auto-update off for most marketplaces that are not Anthropic's. Whether asking is enough is open.

### C3: A pinned knowhere entry gets nothing merged here
- owner: Bruk Habtu

When the intent was written the entry was pinned to `ee09a0d`, whose install script installs the command from `main`, so a copy from it keeps the reported mismatch. The entry is in another repository. Proposed: remove its `sha`, or remove the entry.

### C4: A session that cannot reach the repository after an update cannot have one commit and keep its command
- owner: Bruk Habtu

The intent's outcome is that the skills, the hooks and the command come from one commit. Its constraint is that a session that cannot reach the repository keeps an `asdlc` that is already installed. After an update, with no network or a failing uv, the new folder has no command of its own, so both cannot hold. An older merge gate then judges and counts as working. Proposed: keep the earlier command and say so (R4). The other choice is to refuse merges until the install succeeds. Pushes are C8.

### C5: Nothing gives a person a version to compare
- owner: Bruk Habtu

Two commits do not say which is newer without the repository's history.

### C6: The design rests on behaviour that has not been tried
- owner: Bruk Habtu

No install has been made from an entry with no version. Not tried: how long the folder's name is for a relative-path entry, and whether it is the repository's commit or the last one that changed the plugin's folder; the same for `git-subdir`; whether a copy installed under a version updates to the entry with none; and whether uv installs from a 12-digit commit. If the folder is named for the last commit that changed `plugins/asdlc/`, a change to `src/` alone reaches nobody and R1 fails. Proposed: try these before the plan is written, and change this design when an answer is not the one assumed.

### C7: A plugin reloaded in a running session runs new hooks with an older command
- owner: Bruk Habtu

A reload runs no session start, so the new folder has no command of its own. With no fallback `run-gate` would refuse merges, and `hook run grant` and `hook run revoke` could not run, so a grant would outlive its session until a resume, against `unaccepted-work-on-main.R8`. Proposed: use the last command installed (R8). The cost is that until the next session start the new skills and hooks run with an older command, against the intent's one commit, and nothing says so. The other choice is to refuse merges until a new session, and then the grant still needs a way to be removed. Pushes are C8.

### C8: Whether a command older than the plugin may judge a push is not decided
- owner: Bruk Habtu

The accepted intent `old-install-judges-push` asks that after a failed install a push is not allowed by the word of a command older than the plugin. Its Q1, whether refusing is right or a warning is enough, is open. `unaccepted-work-on-main.R11` is titled "When the install failed, a push in a repository that uses asdlc is refused". Under R4 and R8 an older command is the one a session has, and this spec takes no position on whether it may judge a push, either by the guard or by the merge gate on a push to `main`.
