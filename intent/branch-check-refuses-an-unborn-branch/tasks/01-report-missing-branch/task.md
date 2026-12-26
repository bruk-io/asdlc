---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 2
---
# Task: Report a missing branch only when it was named or the repository uses asdlc

## What to build

Step 1 of the plan. In a repository that does not use asdlc and has a `main`, `asdlc branch check` with no branch named exits 3 with `no branch '<name>'` when the current branch has no commits (after `git switch --orphan gh-pages`), so the `pre-push` hook that `asdlc hook new` writes refuses the push. It should exit 0 and print nothing.

In `src/asdlc/domain/guard.py`, add `reports_missing(named: bool, used: bool) -> bool`, which says whether a branch git does not find is reported: true when the branch was named on the command line or when the repository uses asdlc. Its docstring says that otherwise a current branch with no commits is left alone. The module's docstring stays as it is.

In `branch_check` in `src/asdlc/cli.py`, keep whether a name was given (`named = bool(name)`) before `name = name or git.current_branch(root)` overwrites it. Make the refusal `if name and not git.has_branch(root, name)` raise `no branch '<name>'` with `NO_TARGET` only when `reports_missing(named, used)` is also true. Otherwise the command goes on: `used` is false, so `found` stays empty, nothing is judged and it exits 0. Import the function on the line that imports `uses_asdlc`.

In `tests/domain/test_guard.py`, test `reports_missing` for the four combinations of `named` and `used`.

In `tests/test_cli.py`, run `asdlc branch check` on a real branch with no commits, made with `git switch --orphan gh-pages`:

- with the `without_asdlc` fixture and no branch named: status 0, nothing on stdout or stderr (R1);
- with the `repository` fixture and no branch named: status 3 and `no branch 'gh-pages'` on stderr (R2);
- with each of the two, `asdlc branch check gh-pages`: status 3 and the same message (R3).

The existing tests `test_a_branch_that_matches_nothing_is_status_3` and `test_branch_check_without_asdlc_still_wants_a_branch_and_a_main` stay as they are.

Do not change the script `git_hook` writes in `src/asdlc/presentation/hook.py`, or `_guard_hook` in `src/asdlc/cli.py`.

An asdlc repository goes on refusing a push of another branch while `HEAD` has no commits. The spec's C1 records that this is left as it is.

## Done when

- `asdlc branch check` with no branch named, on a branch with no commits in the `without_asdlc` repository, exits 0 and prints nothing, and a test in `tests/test_cli.py` shows it (R1).
- The same in the `repository` fixture exits 3 and reports `no branch 'gh-pages'`, and a test shows it (R2).
- `asdlc branch check gh-pages` exits 3 and reports `no branch 'gh-pages'` in both repositories, and tests show it (R3).
- `tests/domain/test_guard.py` tests the four cases of `reports_missing`.
- `src/asdlc/presentation/hook.py` and `_guard_hook` are unchanged.
- `just check` passes.
