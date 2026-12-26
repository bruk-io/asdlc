---
kind: plan
---
# Plan: A push from a branch with no commits is refused in a repository without asdlc

## Files that change

- src/asdlc/domain/guard.py
- src/asdlc/cli.py
- tests/domain/test_guard.py
- tests/test_cli.py

## Order of work

### Step 1: Report a missing branch only when it was named or the repository uses asdlc
- delivers: R1, R2, R3

In `src/asdlc/domain/guard.py`, add a function `reports_missing(named: bool, used: bool) -> bool` that says whether a branch git does not find is reported: true when the branch was named on the command line or when the repository uses asdlc. Its docstring says that otherwise a current branch with no commits is left alone. In the module's docstring, the last paragraph about a repository that does not use asdlc stays true as it is.

In `branch_check` in `src/asdlc/cli.py`, keep whether a name was given (`named = bool(name)`) before the line `name = name or git.current_branch(root)` overwrites it. Change the refusal `if name and not git.has_branch(root, name)` so that it raises `no branch '<name>'` with `NO_TARGET` only when `reports_missing(named, used)` is also true. Otherwise the command goes on: `used` is false, so `found` stays empty, nothing is judged and it exits 0. Import the function beside `uses_asdlc`.

In `tests/domain/test_guard.py`, test `reports_missing` for the four combinations of `named` and `used`.

In `tests/test_cli.py`, run `asdlc branch check` on a real branch with no commits, made with `git switch --orphan gh-pages`:

- with the `without_asdlc` fixture and no branch named: status 0, nothing on stdout or stderr (R1);
- with the `repository` fixture and no branch named: status 3 and `no branch 'gh-pages'` on stderr (R2);
- with each of the two, `asdlc branch check gh-pages`: status 3 and the same message (R3).

The existing tests `test_a_branch_that_matches_nothing_is_status_3` and `test_branch_check_without_asdlc_still_wants_a_branch_and_a_main` cover a name that is not the current branch, and stay as they are.

The script `git_hook` writes in `src/asdlc/presentation/hook.py` and `_guard_hook` in `src/asdlc/cli.py` are not changed. Run `just check`.

## Risks

- The change could let a repository that uses asdlc through, or stop reporting a mistyped name. The tests for R2 and R3 cover both. There is only the one step, so it is also the riskiest.
- C1: a repository that uses asdlc still refuses `git push origin main` while `HEAD` has no commits. The spec records that this is left as it is, and nothing here changes it.
- The `pre-push` hook runs the `asdlc` on `PATH`, so someone who installed it gets the fix only when that command is updated.

## Proof

- R1: in `tests/test_cli.py`, the test on a branch with no commits in the `without_asdlc` repository exits 0 and prints nothing.
- R2: in `tests/test_cli.py`, the same in the `repository` fixture exits 3 and reports `no branch 'gh-pages'`.
- R3: in `tests/test_cli.py`, `asdlc branch check gh-pages` exits 3 and reports `no branch 'gh-pages'` in both repositories, and the two existing tests named in step 1 still pass.
- `tests/domain/test_guard.py` passes for the four cases of `reports_missing`, and `just check` passes.
