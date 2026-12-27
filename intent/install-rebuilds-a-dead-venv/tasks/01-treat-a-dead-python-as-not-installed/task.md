---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 2
---
# Task: Treat an environment whose Python cannot be run as not installed

## What to build

Step 1 of `intent/install-rebuilds-a-dead-venv/plan.md`. `plugins/asdlc/scripts/install` does not rebuild the environment in its data folder when the Python in it has gone: it tests only `[ -x "$venv/bin/asdlc" ]`, which still passes. It exits 0 and the command cannot be run.

In that script, test `[ -x "$venv/bin/python" ]`, which fails when the link's target is missing, in the three places that decide whether an environment is there:

- The `if` that starts an install also starts one when the test fails. The step inside it already removes such an environment, makes it with `uv venv` and installs the package, and a failure of either already goes to `fail`.
- The line that keeps the old stamp when `git ls-remote` gives no commit requires the test too. Without it the source stays `git+$repository@$ref` and the stamp written is the version alone.
- The `restore` branch checks it after its check of `venv/bin/asdlc`, and calls `fail` with a reason that names `$venv/bin/python` as missing and says to start a new session.

In the script's header or the comment above the stamp, say that an install is also made again when its Python has gone. Do not run the Python to see that it works.

In `tests/test_install.py`, using the `installed` fixture, make a dead Python by replacing the `venv/bin/python` of a finished install with a link to a path that is not there. Add tests for:

- A second start with the repository reachable and unchanged.
- A second start after `main_at(home, None)`.
- A second start with a `uv` stand-in that fails.
- `restore` after a finished install.

`test_after_clear_the_new_session_gets_a_copy_with_nothing_installed` builds `venv/bin/asdlc` alone, so give it a `venv/bin/python` that can be run as well.

This is written for the script with one environment, at `venv` under the data folder. Step 4 of `merged-changes-reach-installs` and `old-install-judges-push` also change the script (area of concern C1 in the spec, owner Bruk Habtu, who has which is built first). Check the script before starting: if it no longer has one environment, stop, because the plan needs revising before this is built.

## Done when

- With `venv/bin/python` missing and the repository reachable and unchanged, a second start installs again, exits 0, and leaves `venv/bin/python` and the session's copy, and a test shows it.
- With `venv/bin/python` missing and the repository unreachable, a second start installs from `@main` and the stamp is the version alone, and a test shows it.
- With `venv/bin/python` missing and a `uv` that fails, the script exits 1 and says why on stderr, and a test shows it.
- After `/clear` (`restore`) with `venv/bin/python` missing, the script exits 1, names the missing Python on stderr, says to start a new session and does not call `uv`, and a test shows it.
- The script's header or stamp comment says an install is made again when its Python has gone.
- `test_an_installed_plugin_fetches_the_commit_main_names_once` and `test_an_install_is_kept_when_the_repository_cannot_be_reached` pass unchanged.
- `just check` passes.
