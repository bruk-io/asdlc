---
kind: plan
---
# Plan: A venv whose Python has gone is not rebuilt, and install reports success

## Files that change

- plugins/asdlc/scripts/install
- tests/test_install.py

## Order of work

### Step 1: Treat an environment whose Python cannot be run as not installed
- delivers: R1, R2, R3

In `plugins/asdlc/scripts/install`, test `[ -x "$venv/bin/python" ]` in the three places that decide whether an environment is there:

- The `if` that starts an install also starts one when that test fails. The step inside it already removes such an environment, makes it with `uv venv` and installs the package, and a failure of either already goes to `fail` (R1, R2).
- The line that keeps the old stamp when `git ls-remote` gives no commit requires the test too. Without it the source stays `git+$repository@$ref` and the stamp written is the version alone (R1).
- The `restore` branch checks it after its check of `venv/bin/asdlc`, and calls `fail` with a reason that names `$venv/bin/python` as missing and says to start a new session (R3).

In the script's header or the comment above the stamp, say that an install is also made again when its Python has gone.

In `tests/test_install.py`, make a dead Python by replacing the `venv/bin/python` of a finished install with a link to a path that is not there, using the `installed` fixture. The stand-in `uv` writes `python` with a shell redirect, which would follow a link, but the script removes the environment first. Add tests for:

- A second start with the repository reachable and unchanged installs again, exits 0, and leaves `venv/bin/python` and the session's copy.
- A second start with `main_at(home, None)` installs from `@main`, and the stamp is the version alone.
- A second start with a `uv` stand-in that fails exits 1 and says why.
- `restore` after a finished install with a dead Python exits 1 and names it.

`test_after_clear_the_new_session_gets_a_copy_with_nothing_installed` builds `venv/bin/asdlc` alone, so also give it a `venv/bin/python` that can be run.

Run `just check`.

## Risks

- A test that is wrong about a working environment would install again at every start, and fail a session that is offline. `test_an_installed_plugin_fetches_the_commit_main_names_once` and `test_an_install_is_kept_when_the_repository_cannot_be_reached` cover this and have to pass unchanged.
- The rebuild removes the environment before making it. If it then fails, the hooks have no command until a later start succeeds. Today's command cannot be run either, so nothing that worked is lost.
- C1: `merged-changes-reach-installs` and `old-install-judges-push` also change `scripts/install`. This plan is for the script with one environment, at `venv` under the data folder. If step 4 of `merged-changes-reach-installs` is built first, the test has to go into each place that asks whether a folder's environment is there or working, as C1 lists, and this plan needs revising before it is built. Which is built first is for Bruk Habtu.

## Proof

- R1: the two new tests in `tests/test_install.py` for a dead Python, with the repository reachable and not.
- R2: the new test there with a failing `uv`: exit status 1 and the reason on stderr. This script has one environment, so there is no other command to use.
- R3: the new `restore` test there: exit status 1, stderr names the missing Python, and `uv` is not called again.
