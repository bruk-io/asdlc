---
kind: plan
---
# Plan: A failed install does not leave an older command judging a push

## Files that change

- plugins/asdlc/scripts/command
- plugins/asdlc/scripts/install
- plugins/asdlc/scripts/run-gate
- tests/test_gate.py
- tests/test_install.py
- README.md

## Order of work

### Step 1: Tell whether the plugin folder's command is the current one
- delivers: R3

The folders and the `installed` marker this needs are on `main`, from `merged-changes-reach-installs`, so nothing waits (C5).

In `plugins/asdlc/scripts/command`, add `command current` beside `command folder`. It prints nothing. It succeeds only when `CLAUDE_PLUGIN_ROOT` is set, the folder's own place under `asdlc/by/` holds the file `installed`, and `runnable` holds for its `venv`. Say so in the header comment.

In `plugins/asdlc/scripts/install`, make the marker of a checkout hold a sum of what was installed. An installed plugin's marker stays as it is.

- Add a shell function that takes a folder and prints one `cksum` over the `cksum` of each file among `pyproject.toml`, `README.md` and those under `src/`, by relative path in `LC_ALL=C` order. It leaves out whatever is under a `__pycache__` or `*.egg-info` folder, on both sides of the comparison. Running the checkout writes the first into `src/`, and building it writes `src/asdlc.egg-info` into the copy that was built.
- After `install_own` has installed a checkout, write into `$own/installed` the sum of `$data/source`, the copy that was built. For an installed plugin keep the `touch`.
- For a checkout, outside `restore`, remove `$own/installed` when it does not hold the sum of `$checkout` as it is now. Do this before the loop that takes the lock, so that a start which gives up on a held lock leaves no stale marker either. A marker with no sum, as `main` writes today, is removed by this.
- When a checkout's install fails and `$venv` is `runnable`, keep that environment and report it with `earlier "$venv"`, marker or no marker. Without this, removing the marker would send the failure to the branch that copies another folder's command over this folder's own, which would change what lint, grant and revoke run.

In `tests/test_install.py`, with `checkout_of` and the stand-in `uv`:

- a failed reinstall after a file under `src/` changed leaves no marker and keeps the folder's own command, also when a newer command from another folder is there;
- a failed reinstall with unchanged source keeps the marker, also after a `__pycache__` file appeared under `src/`;
- with the stand-in `uv` made to write `src/asdlc.egg-info` into the source it installs from, as a real build does, a failed reinstall with unchanged source keeps the marker, and still does when the checkout's own `src/asdlc.egg-info` appeared or changed since the install;
- a start that gives up on a held lock removes the marker when the source changed and keeps it when not;
- `command current` succeeds for a marked folder, and fails for one that has no marker, whose Python is gone, or that has only another folder's command.

### Step 2: Refuse a push when the command is not the current one
- delivers: R1, R2, R4, R5

In `plugins/asdlc/scripts/run-gate`, before the lines that choose the command and call `asdlc hook run "$1"`, for both `merge` and `guard`:

1. Take the Bash command out of the input. If `main` by then has the reader of `tool_name` and `tool_input.command` that the plan of `broken-install-refuses-only-pushes` adds, use it. Otherwise read the `command` string with POSIX tools, to its closing quote past any `\"`, with no `jq` and no Python. Whichever reader is used, its text still holds the JSON escapes, so before the match turn `\"` into `"`, and `\n` and `\t` into spaces. When a `Bash` call's command cannot be read, look at the whole input. A call to another tool has no command and is not checked here.
2. Look for `git` as a word, then its options, then `push` as a word. An option's argument may be quoted, as in `git -C "a folder" push`, and `-C`, `-c`, `--git-dir`, `--work-tree` and `--namespace` take one. So `git stash push` does not match, and `echo "git push"` does.
3. When it matches and `"${0%/*}/command" current` fails, ask of the call's `cwd`, and of each folder a `git -C` in the command names, whether it is in a repository that uses asdlc. Resolve a relative `-C` against `cwd`, several in one `git` call one after the other, and a leading `~/` against `$HOME`.
4. When any of them uses asdlc, write the reason on stderr and exit 2, without calling asdlc. The reason says that the push was refused because the installed `asdlc` command is not the current one of this plugin folder, and to start a new session with uv installed and the network up, or to push by hand in a terminal (R4).

Otherwise the script goes on as it does today.

Move the loop over `origin/main` and `main` into a shell function that both this check and the fallback use. For this check it lists with `git ls-tree --full-tree`: without it, `ls-tree` run from a subfolder finds no `intent` and a push from there would get through. The fallback keeps the listing it has, so that nothing changes for a command with no push (R5).

A marker now refuses pushes, so this step also closes two races in `plugins/asdlc/scripts/install`. A checkout's marker is written to a temporary file and moved into place, so that no start reads it without its sum. And a stale marker is looked for again after the lock loop, because the start that held the lock may have marked an older source. The sum also leaves out `.DS_Store` and editor swap and backup files, which would otherwise refuse pushes after a failed reinstall of source that did not change.

Change the header comment of the script to say that a push is refused until the folder's own command is installed. In `README.md`, say the same under Install and under Who may merge, where it now says that after a failed install the session uses an earlier one.

In `tests/test_gate.py`, under `merge` and under `guard`:

- with only an earlier command, under `by/` or in `asdlc/venv`, one that would allow the call, a `git push` is refused, and the message names what to do;
- so are `git -C <folder> push` from outside any repository, a push after a `cd` written on a new line, and a push from a subfolder of the repository;
- with a marked folder of its own, the push is passed to that command;
- `gh pr merge 5`, `git stash push` and `ls`, with `git push` in the call's `description`, are passed to the earlier command;
- with only an earlier command, a push in a repository that does not use asdlc is not refused.

`test_what_asdlc_answers_is_passed_on` and `test_the_gate_calls_the_command_that_is_chosen` send `git push` to a command that is not the folder's own. Give the first a marked folder of its own, and the second `gh pr merge 5`.

## Risks

- Step 2 is the riskiest. A reader that returns too little lets the older command judge a push, and one that matches too much refuses ordinary commands in every session with no current install.
- A session with no current install cannot push from Claude, with a grant or without (C1). This includes the time after `/reload-plugins` with a changed folder (C2), and a command from another folder that is not older (C3).
- `asdlc task start` and `asdlc task stop` still push with the session's command, so the intent's outcome is not met for them (C4).
- A push through an alias or a script, or after a `cd` from a repository that does not use asdlc, is not seen (C6). Nor is a `git -C` whose folder is written with a variable.
- A checkout's source can change during a session. Its marker stays until the next start, so the command installed at the start still judges. No requirement covers this.
- In a checkout, any change to `README.md` changes the sum, so a failed reinstall after it refuses pushes.
- A checkout that fails to install keeps its own environment even when that was first copied from another folder and a newer one has been installed since.
- `broken-install-refuses-only-pushes` changes the same script and its tests. Whichever is built second starts from what is there and keeps the other's cases.

## Proof

- R1: `tests/test_gate.py`, the pushes with only an earlier command are refused under both hooks, also through `git -C` and from a subfolder. `tests/test_install.py`, a failed reinstall of a changed checkout leaves no marker.
- R2: `tests/test_gate.py`, a plugin folder with no environment of its own, beside another folder's marked command, has its push refused.
- R3: `tests/test_gate.py`, a marked folder's push is passed to its command with no network in play. `tests/test_install.py`, a failed reinstall with unchanged source keeps the marker.
- R4: `tests/test_gate.py`, stderr says the command is not the current one of this plugin folder and what to do.
- R5: `tests/test_gate.py`, the merge, `git stash push` and `ls` are passed to the earlier command, and the tests of the fallback still pass. `tests/test_install.py`, a failed reinstall of a changed checkout keeps the folder's own command.

`just check` exits 0.
