---
kind: plan
---
# Plan: eval new reads .asdlc/checks before it fetches

## Files that change

- src/asdlc/cli.py
- tests/test_cli.py

## Order of work

### Step 1: fetch before `eval new` reads main
- delivers: R1, R2, R3, R4, R5

In `src/asdlc/cli.py`, `eval_new` calls, in order, `_repository`, the check of the name with `scaffold.well_named`, `git.file_at` for `build.CHECKS`, and then `_fetched(options, must=False)`. Reorder it to:

1. the check of the name, which still raises `click.UsageError`;
2. `_fetched(options, must=False)`;
3. `_repository(options)`, which has to follow the fetch because `git.base` in `src/asdlc/io/git.py` picks `origin/main` or `main` by which exists when it is asked;
4. the read of the checks, and the rest as it is.

There is still one fetch. `_fetched` keeps its code: it does nothing without a remote named `origin`, and with `must=False` a failed fetch prints a warning on stderr and returns. Change its docstring, which names only the `task` commands, to cover `eval new`.

In `tests/test_cli.py`, add tests beside `test_eval_new_writes_a_case_from_a_merged_pull_request`, on the `remote` and `gh` fixtures with the `_merged_fix` helper. `_merged_fix` pushes its own `.asdlc/checks`, holding `true`, so it leaves `origin/main` up to date. A test that needs a stale clone moves it back afterwards with `git update-ref refs/remotes/origin/main <old commit>`. A test that needs a failing fetch runs `git remote set-url origin` with a path that is not there.

- Added: before `_merged_fix`, commit the removal of `.asdlc/checks` and push it. That commit is the old one.
- Changed: the old commit is the clone's first, where the file holds `echo checked`.
- No remote: after `_merged_fix`, run `git remote remove origin`.
- Fetch fails: after `_merged_fix`, set the URL to the missing path.
- Fetch fails with no checks last fetched: commit the removal and push it, then set the URL to the missing path. This needs no `_merged_fix`, because the command stops before it asks for the pull request.

## Risks

- There is one step, and the risk in it is the order of the calls. With `_repository` left above the fetch, a clone that gets its first `origin/main` from that fetch would still be judged by the local `main`.
- With the name checked first, a badly formed name outside a repository exits 2 where it now exits 4.
- C1: in a clone whose fetch settings leave out `main`, the fetch succeeds, nothing warns, and `eval new` reads the `main` it already has or finds none. The spec records this limit as accepted, so the plan does not work around it.
- Step 4 of the plan for `unreadable-document-gives-a-finding`, which covers a requirement still in tasks, also edits `eval_new`, where it reads `task.md`. Whichever is built second builds on the first.

## Proof

All tests are in `tests/test_cli.py`.

- R1: in a clone whose `origin/main` predates `.asdlc/checks`, with no `git fetch` run by the test, `eval new` exits 0 and the case's checks are `true`.
- R2: in a clone whose `origin/main` holds `echo checked` while the remote's holds `true`, the case's checks are `true` and not `echo checked`.
- R3: with no remote, `eval new` exits 0, the case's checks are those on the local `main`, and stderr has no "could not fetch from the remote".
- R4: with a fetch that fails, `eval new` exits 0 and writes the case with the checks last fetched. With no checks in what was last fetched, it exits 1, says "main has no .asdlc/checks" and writes no case.
- R5: with a fetch that fails, stderr has "could not fetch from the remote, so this is as of the last fetch".

`just check` passes.
