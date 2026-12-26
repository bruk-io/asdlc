---
kind: plan
---
# Plan: The guard passes everything when git cannot compute the diff

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/guard.py
- src/asdlc/presentation/hook.py
- src/asdlc/cli.py
- tests/io/test_git.py
- tests/domain/test_guard.py
- tests/presentation/test_hook.py
- tests/test_cli.py
- tests/test_task_stop.py

## Order of work

### Step 1: Say that the diff failed, and have `asdlc branch check` refuse on it
- delivers: R1, R2, R7, R8

- In `src/asdlc/io/git.py`, `changed_since` gives `tuple[tuple[str, ...], str | None]`, as `uncommitted` in the same file does. The second value is None when `git diff` exits 0. Otherwise it is what git printed on stderr, stripped, which can be empty, and there are no files. `_git` drops stderr, so `changed_since` runs `git` itself.
- In `src/asdlc/domain/guard.py`, add `undiffed(branch: str, ref: str, said: str) -> str`. It says that what the branch changed could not be worked out, names the branch and the ref it was compared with, and gives what git printed. All three callers use it.
- In `src/asdlc/cli.py`, `branch_check` takes both values inside `if used:`. When the second is not None it calls `_fail(undiffed(name, ref, said), FAILED)` before `_emit`, so nothing is printed on stdout. A repository that does not use asdlc never gets as far as the diff. The git `pre-push` hook passes status 1 on as it is, so `git_hook` in `src/asdlc/presentation/hook.py` does not change.
- The other three calls, in `_guard_hook`, `_guarded` and `task_stop`, take the files from the pair and ignore the failure, so they answer as they do now until steps 2 and 3.

Tests: `tests/domain/test_guard.py` for the words, an empty `said` included. In `tests/io/test_git.py`, the assertions on `changed_since` take the new shape, and a new test compares a branch made with `git switch --orphan` and gets no files and git's words. In `tests/test_cli.py`, `branch check` in a `--depth 1` clone whose `origin/main` was moved by `git fetch --depth 1` exits 1 with nothing on stdout, plain, with `--json` and with `-q`, and names the branch, `origin/main` and git's words on stderr. A branch that changes nothing exits 0.

### Step 2: Refuse the push in the hook
- delivers: R3, R4, R7, R8

- In `src/asdlc/presentation/hook.py`, add `unjudged_denial(reason: str) -> str`, which gives the deny JSON with a reason and no list of files, in the shape of `push_denial`. The reason starts `asdlc guard:` and says the branch was not pushed.
- In `src/asdlc/cli.py`, `_guard_hook` looks at the failure before the files, after `_uses_asdlc`. When `git diff` failed it prints `unjudged_denial(undiffed(name, ref, said))` and judges no file of that branch. If the loop over several folders of `push-behind-shell-syntax-seen` is built by then, the denial ends the loop, as a `push_denial` does.

Tests: `tests/presentation/test_hook.py` for the JSON. In `tests/test_cli.py`, with `guard_hook`: a push on a branch with no merge base with main is denied, and the reason names the branch, the ref and git's words. A push of a branch that changes nothing is allowed. The test of a repository without asdlc stays as it is.

### Step 3: Refuse in `asdlc task stop`, at both reads
- delivers: R5, R6, R7, R8

- In `src/asdlc/cli.py`, `_guarded` calls `_fail(undiffed(branch, git.REMOTE_MAIN, said), FAILED)` when the diff failed, before the test for no changed file.
- In `task_stop`, the read after `main` is merged in does the same, before `build.plan_only`, so before any check, push, comment or change to the pull request.

Tests in `tests/test_task_stop.py`, on the `started` fixture:

- First read: replace the remote's `main` with a commit of the same files and no history in common, so the diff has no merge base. `task stop` exits 1, gives git's words and not "changes no file", the remote's task branch does not move, the pull request stays a draft, and no comment is added.
- Second read: after a merge of `main` git has a merge base, so no real repository state is known that fails only this read. The test wraps `asdlc.io.git.changed_since` so that the first call runs for real and the second gives a failure, and checks the same things, and that no check ran.
- The existing test or a new one holds that a branch that changes nothing is told it changes no file.

## Risks

- The riskiest step is step 1: `changed_since` changes shape, and a caller that tests the pair in place of the files would always see a branch with changes. `tests/test_task_stop.py` and `tests/test_cli.py` run all four calls.
- A branch with no history in common with `main`, such as one made with `git switch --orphan`, can no longer be pushed through either hook (C1). The spec records that an agent decided, in the owner's place, to accept that.
- The same hook and function are worked on elsewhere. `guard-judges-what-is-pushed` also has `changed_since` say that it failed, `guard-reads-non-ascii-names` changes how it reads names, and `push-behind-shell-syntax-seen` and `guard-ignores-cd` change `_guard_hook`. Whichever is built later builds on the earlier one and keeps the refusal for each branch it judges.
- The test of the second read in step 3 replaces the reading of git, so it shows what `task stop` does with a failure and not that git can produce one there.
- Whether `asdlc task stop` reaches the first read in a `--depth 1` clone was not tried, here or by the audit. The test of step 3 uses an unrelated `main` for that reason.

## Proof

- R1: `tests/test_cli.py`, `branch check` in the shallow clone exits 1 with an empty stdout, plain, `--json` and `-q`.
- R2: the same tests find the branch, the ref and git's words on stderr; `tests/domain/test_guard.py` for `undiffed`.
- R3: `tests/test_cli.py`, `guard_hook` denies the push; its test of a repository without asdlc passes unchanged.
- R4: the same denial's reason holds the branch, the ref and git's words; `tests/presentation/test_hook.py` for the JSON.
- R5: `tests/test_task_stop.py`, both reads: exit 1, nothing pushed, the pull request still a draft.
- R6: the same tests find git's words and no "changes no file".
- R7: `tests/io/test_git.py`, an empty diff gives no files and None; `tests/test_cli.py`, `branch check` exits 0 and the hook allows the push; `tests/test_task_stop.py`, `task stop` says the branch changes no file.
- R8: the tests of the guard, of `branch check`, of the hook and of `task stop` that are there now pass, with only the assertions on `changed_since` reshaped.
- All of them: `just check` exits 0.
