---
kind: plan
---
# Plan: Spec, plan and task commands refuse a just-merged document because nothing fetches first

## Files that change

- src/asdlc/cli.py
- tests/test_cli.py
- README.md

## Order of work

### Step 1: the four commands fetch before they read main
- delivers: R1, R2, R3, R4, R5, R6, R7, R8

In `src/asdlc/cli.py`, call `_fetched(options, must=False)` in four places, each after the repository is found and before anything reads `main`:

- `spec_new` and `plan_new`: after `_repository(options)` and before `_on_branch`.
- `task_new`: after `_repository(options)` and before `_on_branch`. It reads the plan from the checkout once it is on `tasks/<slug>`, so a branch made after the fetch holds the remote's plan.
- `branch_new`: after the check that there is a repository with a `main`, and before `git.documents_on`.

`_fetched` already does nothing without a remote named `origin`, and on a failed fetch prints the warning with `click.echo`, which `-q` does not silence. `git.fetch` in `src/asdlc/io/git.py` already runs with `GIT_TERMINAL_PROMPT=0`, no terminal and the 20 seconds of `FETCH_LIMIT`, so neither changes. Change the docstring of `_fetched` so that it no longer speaks of `task` commands alone. A command fetches on every run, also one that finds its branch already there, and such a branch is switched to and not moved. `intent_new` and `intent_close` are not changed.

In `tests/test_cli.py`, add tests on the `remote` fixture of `tests/conftest.py`. Its remote's `main` holds the `claims` intent, spec, plan and two tasks, so each case uses a document that is not there yet:

- Merged and not fetched: push the document to the remote's `main` from `second_clone(remote)` with `commit_files`, then run the command in the first clone. Cases: `spec new <slug>` after a new intent, `plan new <slug>` after a new spec, `plan new claims/03-export` after its `task.md`, `task new` after a new plan, and `branch new` for a branch whose document was just pushed.
- No remote: the four commands on the `repository` fixture exit as they did, and stderr says nothing about a fetch, also with `-v`.
- Failed fetch: set `origin`'s URL to a path that is not there, as `test_a_fetch_that_fails_warns_and_the_tasks_are_as_last_fetched` does. For each of the four, one run whose document was fetched before the URL changed exits 0 with the warning, and one run that is refused, with `-q`, has the warning on stderr ahead of the reason and nothing on stdout.

`test_only_the_task_commands_fetch` stays true of the commands it lists, but its name does not. Rename it to say which commands do not fetch.

In `README.md`, say where the commands are listed that `spec new`, `plan new`, `task new` and `branch new` fetch first, and that when the fetch fails they say so and read what was last fetched.

## Risks

- There is one step, so it is the riskiest. The four commands now wait on the network, up to 20 seconds each when the remote does not answer.
- A test that runs one of the four in a clone of `remote` now fetches. Run `just check` to find one that relied on the clone being behind.
- `refused-new-keeps-the-checkout` is accepted and changes the same commands in `src/asdlc/cli.py`. Whichever is built second has to keep the fetch ahead of every read of `main`, including a read made to decide whether to switch at all.
- C1 and C2: `intent new` and `intent close` still read `main` as last fetched, as decided in the spec.
- C3: a clone that does not fetch the remote's `main` is still refused, and no test or README line should promise otherwise.

## Proof

The tests named here are the ones step 1 adds to `tests/test_cli.py`, unless said otherwise. `just check` passes.

- R1: `spec new` after an intent pushed from the second clone exits 0, prints the path of `spec.md`, and `spec/<slug>` holds `intent.md`.
- R2: `plan new <slug>` after a pushed `spec.md`, and `plan new claims/03-export` after a pushed `task.md`, each exit 0 and print the plan's path.
- R3: `task new` after a pushed `plan.md` exits 0, and the written `task.md` delivers what the pushed plan's step delivers.
- R4: `branch new` after a pushed document exits 0 and prints the branch, which holds that document.
- R5: the no-remote cases, with the exit status and stdout as before and no word of a fetch on stderr.
- R6: with the remote unreachable, each of the four exits 0 when its document had been fetched.
- R7: with the remote unreachable and `-q`, each of the four refusals has "could not fetch from the remote, so this is as of the last fetch" on stderr ahead of the reason, and nothing on stdout. The successful runs have the same warning.
- R8: `test_a_fetch_gives_up_at_its_limit` in `tests/io/test_git.py` shows the limit is kept. A person reads that the four commands call `_fetched`, that `git.fetch` sets `GIT_TERMINAL_PROMPT=0` and starts a session with no terminal, and that `FETCH_LIMIT` is 20.
