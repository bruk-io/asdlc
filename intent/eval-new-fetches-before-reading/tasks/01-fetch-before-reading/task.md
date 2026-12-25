---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5]
size: 2
---
# Task: eval new fetches before it reads .asdlc/checks

## What to build

Step 1 of the plan: `asdlc eval new` fetches before it reads main.

In `src/asdlc/cli.py`, `eval_new` calls, in order, `_repository`, the check of the name with `scaffold.well_named`, `git.file_at` for `build.CHECKS`, and then `_fetched(options, must=False)`. Reorder it to:

1. the check of the name, which still raises `click.UsageError`;
2. `_fetched(options, must=False)`;
3. `_repository(options)`, which has to follow the fetch because `git.base` in `src/asdlc/io/git.py` picks `origin/main` or `main` by which exists when it is asked;
4. the read of the checks, and the rest as it is.

There is still one fetch. `_fetched` keeps its code: it does nothing without a remote named `origin`, and with `must=False` a failed fetch prints a warning on stderr and returns. Change its docstring, which names only the `task` commands, to cover `eval new`. No new decision is made, so nothing is added to `domain`.

In a clone whose fetch settings leave out `main`, the fetch succeeds and nothing warns. The spec records that limit as accepted (C1), so do not work around it.

In `tests/test_cli.py`, add tests beside `test_eval_new_writes_a_case_from_a_merged_pull_request`, on the `remote` and `gh` fixtures with the `_merged_fix` helper. `_merged_fix` pushes its own `.asdlc/checks`, holding `true`, so it leaves `origin/main` up to date. A test that needs a stale clone moves it back afterwards with `git update-ref refs/remotes/origin/main <old commit>`. A test that needs a failing fetch runs `git remote set-url origin` with a path that is not there.

- Added (R1): before `_merged_fix`, commit the removal of `.asdlc/checks` and push it. That commit is the old one.
- Changed (R2): the old commit is the clone's first, where the file holds `echo checked`.
- No remote (R3): after `_merged_fix`, run `git remote remove origin`.
- Fetch fails (R4, R5): after `_merged_fix`, set the URL to the missing path.
- Fetch fails with no checks last fetched (R4): commit the removal and push it, then set the URL to the missing path. This needs no `_merged_fix`, because the command stops before it asks for the pull request.

Step 4 of the plan for `unreadable-document-gives-a-finding` (task `04-read-one-document-safely`) also edits `eval_new`, where it reads `task.md`. Whichever is built second builds on the first.

## Done when

- In a clone whose `origin/main` predates `.asdlc/checks`, with no `git fetch` run by the test, `eval new` exits 0 and the case's checks are `true`.
- In a clone whose `origin/main` holds `echo checked` while the remote's holds `true`, the case's checks are `true` and not `echo checked`.
- With no remote, `eval new` exits 0, the case's checks are those on the local `main`, and stderr has no "could not fetch from the remote".
- With a fetch that fails, `eval new` exits 0 and writes the case with the checks last fetched.
- With a fetch that fails and no checks in what was last fetched, `eval new` exits 1, says "main has no .asdlc/checks" and writes no case.
- With a fetch that fails, stderr has "could not fetch from the remote, so this is as of the last fetch".
- The docstring of `_fetched` covers `eval new`.
- `just check` passes.
