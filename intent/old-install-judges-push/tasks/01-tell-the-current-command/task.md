---
kind: task
step: 1
delivers: [R3]
size: 5
---
# Task: Tell whether the plugin folder's command is the current one

## What to build

Step 1 of `intent/old-install-judges-push/plan.md`. Read that step and the spec's Design before starting. After this task nothing is refused that was not before: task `02-refuse-a-push` does that with `command current`.

This is a 5 for its moving parts: a sum written at one start and compared at a later one, a check that has to run before the lock loop, and a change to what a failed install of a checkout leaves in place.

In `plugins/asdlc/scripts/command`, add `command current` beside `command folder`. It prints nothing. It succeeds only when `CLAUDE_PLUGIN_ROOT` is set, the folder's own place under `asdlc/by/` holds the file `installed`, and `runnable` holds for its `venv`. `runnable` is defined below the `folder` branch, so it has to be defined before the new one uses it. Describe the command in the header comment.

In `plugins/asdlc/scripts/install`, make the marker of a checkout hold a sum of what was installed. An installed plugin's marker stays as it is.

- Add a shell function that takes a folder and prints one `cksum` over the `cksum` of each file among `pyproject.toml`, `README.md` and those under `src/`, by relative path in `LC_ALL=C` order. It leaves out whatever is under a `__pycache__` or `*.egg-info` folder, on both sides of the comparison: running the checkout writes the first into `src/`, and building it writes `src/asdlc.egg-info` into the copy that was built.
- In `install_own`, after it has installed a checkout, write into `$own/installed` the sum of `$data/source`, the copy that was built. For an installed plugin keep the `touch`.
- For a checkout, outside `restore`, remove `$own/installed` when it does not hold the sum of `$checkout` as it is now. Do this before the loop that takes the lock, so that a start which gives up on a held lock leaves no stale marker either. A marker with no sum, as `main` writes today, is removed by this.
- When a checkout's install fails and `$venv` is `runnable`, keep that environment and report it with `earlier "$venv"`, marker or no marker. Without this, removing the marker would send the failure to the branch that copies another folder's command over this folder's own, which would change what lint, grant and revoke run.

In `tests/test_install.py`, use `checkout_of` and the stand-in `uv` (the `stand_in` fixture).

## Done when

- `command current` prints nothing, succeeds for a marked folder, and fails for one that has no marker, whose Python is gone, or that has only another folder's command.
- A test shows that a failed reinstall after a file under `src/` changed leaves no marker and keeps the folder's own command, also when a newer command from another folder is there.
- A test shows that a failed reinstall with unchanged source keeps the marker, also after a `__pycache__` file appeared under `src/`.
- With the stand-in `uv` made to write `src/asdlc.egg-info` into the source it installs from, as a real build does, a test shows that a failed reinstall with unchanged source keeps the marker, and still does when the checkout's own `src/asdlc.egg-info` appeared or changed since the install.
- A test shows that a start which gives up on a held lock removes the marker when the source changed and keeps it when not.
- The marker of an installed plugin is still an empty file, and `install restore` removes no marker for a changed source.
- `just check` exits 0.
