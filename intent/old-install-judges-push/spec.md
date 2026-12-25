---
kind: spec
---
# Spec: A failed install does not leave an older command judging a push

## Requirements

### R1: After a failed install, a `git push` in a repository that uses asdlc is refused, though an earlier command is there

The failed install is the one for the plugin folder that is running. It does not matter whether the earlier command would allow the push, or whether the session has a grant.

### R2: A `git push` in such a repository is refused while the plugin folder has had no install of its own

This is so after `/reload-plugins`, until a session start installs the folder's command.

### R3: A session with no network whose plugin folder has a current install can push

The install is current when it succeeded for what the folder holds now. In a checkout, a failed reinstall of unchanged source leaves it current. The push is judged as it is today.

### R4: The refusal says that the command is not the plugin's current one, and what to do

### R5: Without a current install, a command that mentions no `git push` is judged as before

Merges by `gh` or a tool, lint, grant and revoke use the last command installed (`merged-changes-reach-installs.R4` and `merged-changes-reach-installs.R8`).

## Design

This is built on the design of `merged-changes-reach-installs`, after its steps 2 and 4 are on `main`. That gives each plugin folder its own environment with a marker `installed`, written after a successful install, and a script that picks the command to call. A fallback copy has no marker. So the folder's own marker says whether the command is current, and nothing needs the network to read it.

- `plugins/asdlc/scripts/command` (new, added by `merged-changes-reach-installs`): gains `command current`, which succeeds only when the folder's own place holds both the marker and a command that can be run.
- `plugins/asdlc/scripts/run-gate`: before it calls asdlc, for either hook, a call whose command line has `git` followed by `push` is checked. When `command current` fails and the repository uses asdlc, it exits 2 with the reason (R1, R2, R4). The older command is not asked. Otherwise it goes on as today (R3, R5). The merge hook is included so that a push the guard's `if` filter misses is refused too. As in today's fallback, a command that only mentions a push is refused with it.
- "The repository uses asdlc" is `intent/` on its `main`, as `run-gate` reads it today. It reads the call's `cwd`, and here also each folder named by `git -C`, and refuses when any of them uses asdlc. Without that, `git -C <folder> push` from outside the repository would get through.
- `plugins/asdlc/scripts/install`: a checkout is installed at every session start, so a marker from an earlier install can outlive a change to the source. The marker holds a sum of what was installed (`pyproject.toml`, `README.md` and `src/`). Before reinstalling, the script removes a marker whose sum is not the source's. When the sum is the same, the marker stays through a failed reinstall (R1, R3). An installed plugin's folder does not change, so its marker is left as it is.
- `tests/test_gate.py`: a push is refused with only an earlier command, under `by/` or in `asdlc/venv`, one that would allow it; also through `git -C`; a marked folder's push is passed to its command; a merge by `gh` is still judged by the earlier one.
- `tests/test_install.py`: a failed reinstall of a checkout with changed source leaves no marker, and with unchanged source keeps it.
- `README.md`: says that a push is refused until the plugin's own command is installed.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A session that is offline with a current install can still push. | R3: the marker is read from disk, and a checkout whose source is unchanged keeps it when the reinstall fails. |

## Open questions from intent

### Q1: Is refusing right, or is a warning enough?
- answer: carried

To C1. The requirements assume refusing.

## Areas of concern

### C1: Refusing or warning is not decided
- owner: Bruk Habtu

Proposed: refuse. With a warning the push is still allowed by the older command's word, which the intent's outcome rules out, and `unaccepted-work-on-main.R11` is titled as refusing. The cost is that a person whose install keeps failing cannot push from a session, grant or not (`unaccepted-work-on-main.R5`), and pushes by hand. If a warning is enough, R1, R2 and R4 change.

### C2: R2 refuses pushes where no install has failed
- owner: Bruk Habtu

The intent's outcome speaks of a failed install. After `/reload-plugins` none has run, yet the command is older than the plugin. Proposed: refuse (R2), since the two look the same on disk and the harm is the same. The cost is that a reload, in a session that was fine, stops pushes until a new session.

### C3: A command from another folder is refused even when it is not older
- owner: Bruk Habtu

The last command installed can come from a newer commit, installed by another session, or from the same source in another folder. The design does not compare them, because two commits do not say which is newer. Proposed: refuse all of them.

### C4: `asdlc task start` and `asdlc task stop` push with the session's command
- owner: Bruk Habtu

After a failed install the earlier command is on `PATH` (`merged-changes-reach-installs.R4`). These commands run their own guard and push, and the hook sees no `git push`. So an older command still allows that push, against the intent's outcome, and this design does not stop it. The intent names the hook as affected. Proposed: take it as a separate intent; the other choice is to have `run-gate` refuse these two commands as well.

### C5: The design rests on work that is not built
- owner: Bruk Habtu

`merged-changes-reach-installs` is in tasks. Its step 3 tries behaviour that its design assumes, and a different answer may change the folders and the marker used here. Proposed: plan and build this after its step 4 is on `main`. Until then a failed install on `main` still leaves the older command judging pushes.

### C6: A push written another way is not seen
- owner: Bruk Habtu

A push through an alias or a script, or after a `cd` from a repository that does not use asdlc, is not refused by this check. Proposed: accept it here. The intent `guard-ignores-cd` and the one proposed in pull request #197 are about which pushes are seen.
