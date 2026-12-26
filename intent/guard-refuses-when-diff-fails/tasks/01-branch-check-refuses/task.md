---
kind: task
step: 1
delivers: [R1, R2, R7, R8]
size: 3
---
# Task: asdlc branch check refuses when the diff fails

## What to build

Step 1 of the plan: say that the diff failed, and have `asdlc branch check` refuse on it.

"The diff fails" means `git diff` exits non-zero when asked what a branch changed since it left `origin/main`, or `main` where there is no remote. A `--depth 1` clone whose `origin/main` was moved by `git fetch --depth 1` is one such state: there is no merge base. Today the guard takes that as a branch that changes nothing.

- `changed_since` in `src/asdlc/io/git.py` gives `tuple[tuple[str, ...], str | None]`, as `uncommitted` in the same file does. The second value is None when `git diff` exits 0. Otherwise it is what git printed on stderr, stripped, which can be empty, and there are no files. `_git` drops stderr, so `changed_since` runs `git` itself.
- `src/asdlc/domain/guard.py` gets `undiffed(branch: str, ref: str, said: str) -> str`. It says that what the branch changed could not be worked out, names the branch and the ref it was compared with, and gives what git printed. The two tasks after this one use it too.
- In `src/asdlc/cli.py`, `branch_check` takes both values inside `if used:`. When the second is not None it calls `_fail(undiffed(name, ref, said), FAILED)` before `_emit`, so nothing is printed on stdout. Status 4 is not used, because the git `pre-push` hook lets it through when there is no main. A repository that does not use asdlc never gets as far as the diff, so it still prints nothing and exits 0. `git_hook` in `src/asdlc/presentation/hook.py` does not change.
- The other three calls, in `_guard_hook`, `_guarded` and `task_stop`, take the files from the pair and ignore the failure, so they answer as they do now until tasks 02 and 03.

If `main` already has `changed_since` saying that it failed (step 1 of `guard-judges-what-is-pushed` gives it this shape), build on that and add what is missing.

Tests: `tests/domain/test_guard.py` for the words, an empty `said` included. In `tests/io/test_git.py`, the assertions on `changed_since` take the new shape, and a new test compares a branch made with `git switch --orphan` and gets no files and git's words. In `tests/test_cli.py`, `branch check` in the shallow clone described above, and on a branch that changes nothing.

## Done when

- In a `--depth 1` clone with no merge base, `asdlc branch check` exits 1 with nothing on stdout, plain, with `--json` and with `-q`.
- Its stderr names the branch and `origin/main` and gives what git printed.
- `asdlc branch check` on a branch that changes nothing exits 0.
- In a repository that does not use asdlc and has a `main`, `asdlc branch check` still prints nothing and exits 0.
- `just check` exits 0, with the earlier tests unchanged apart from the shape of the assertions on `changed_since`.
