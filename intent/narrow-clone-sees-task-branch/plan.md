---
kind: plan
---
# Plan: In a single-branch or shallow clone, a just-started task reads as not on the remote

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/build.py
- src/asdlc/cli.py
- tests/conftest.py
- tests/io/test_git.py
- tests/domain/test_build.py
- tests/test_task_start.py
- tests/test_task_stop.py
- tests/test_cli.py

## Order of work

### Step 1: Ask the remote about named branches, and bring one in

Groundwork for steps 2 and 3, in `src/asdlc/io/git.py`. Each function that reaches the remote takes the seconds it has left as `limit`, and runs git as `fetch` does where credentials are concerned: `stdin=subprocess.DEVNULL`, `GIT_TERMINAL_PROMPT=0` and `start_new_session=True`. A timeout or a non-zero exit is a failure. `fetch` itself is not changed.

- `remote_heads(root, names, limit) -> frozenset[str] | None`: run `git ls-remote origin refs/heads/<name> ...` and give those of `names` the remote has, or None when it gave no answer. Match each printed ref in full, since an `ls-remote` pattern also matches the end of a longer ref. With no names, give an empty set and start no process: `ls-remote` with no pattern lists everything. `ls-remote` prints what it found on stdout, so unlike `fetch` this one has to read a pipe. Make sure the limit still holds when git has started a helper that keeps the pipe open, for example by writing to a temporary file.
- `drop_remote_ref(root, branch) -> bool`: delete `refs/remotes/origin/<branch>` with `git update-ref -d`. A ref that is not there is no failure.
- `fetch_branch(root, branch, limit) -> bool`: ask `remote_heads` about the branch. When the remote has it, run `git fetch origin +refs/heads/<branch>:refs/remotes/origin/<branch>`. When the remote says it has none, call `drop_remote_ref`. When it gives no answer, or the fetch fails, give False. The two calls share `limit`.
- `fetch_refspecs(root) -> tuple[str, ...]`: every value of `remote.origin.fetch`, from `git config --get-all`.

In `tests/io/test_git.py`, make a `--single-branch` clone of the `remote` fixture's origin and check: `fetch_branch` brings in a branch that another clone pushed; after that branch is deleted on the remote it leaves no ref; with the remote's URL set to a folder that does not exist it gives False and keeps the ref; `remote_heads` does not take `refs/heads/x/task/claims/01-endpoint` for `task/claims/01-endpoint`; and the clone's `remote.origin.fetch` is as it was.

### Step 2: Remove a task's ref that the remote no longer has
- delivers: R7

In `src/asdlc/domain/build.py`, add a pure function that takes the branches under `refs/remotes/origin/` and the clone's fetch refspecs, and gives the `task/` branches that no refspec covers. A refspec covers a branch when the part before its `:`, less any `+`, is `refs/heads/<branch>` or `<branch>`, or is a pattern with `*` that matches one of them, and its other side puts it at `refs/remotes/origin/<branch>`. A negative refspec, one that starts with `^`, takes back what it matches.

In `src/asdlc/cli.py`, `_fetched` starts one deadline, `git.FETCH_LIMIT` seconds, before `git.fetch`. After a fetch that worked, it takes the uncovered branches, asks `git.remote_heads` about them with the time left, and calls `git.drop_remote_ref` for each one the remote does not have. When the remote gives no answer it removes nothing, and treats that as a failed fetch, as building-a-task.R10 says: `task list` and `task show` warn and go on, `task start` and `task stop` exit 1. A clone that fetches every branch has no uncovered branch, so it asks nothing more. `_fetched` gives back the deadline, for step 3. `_after_losing`, which fetches again after a lost claim, does the same removal after a fetch that worked.

Tests:

- `tests/domain/test_build.py`: the new function with the refspec of a full clone (nothing is uncovered), of a single-branch clone, with a pattern that covers some tasks, with a negative one, and with a branch that is not a task's.
- `tests/test_cli.py`: in a `--single-branch` clone, put a task's ref in by hand with the fetch of step 1, delete the branch on the remote, then `task list` and `task show` give the state they give in a clone that never had the ref. `tests/test_cli.py` is where `test_only_the_task_commands_fetch` and the other fetch tests are.

### Step 3: `task start`, `--resume` and `task stop` bring the task's branch in
- delivers: R1, R2, R3, R4, R5, R6

In `src/asdlc/cli.py`, `task_start`, both with and without `--resume`, and `task_stop` call `git.fetch_branch(root, branch_of(id), <time left>)` after `_fetched` and before `read_start`, only when the repository has a remote named `origin`. When it gives False they fail with `could not fetch from the remote` and exit with `FAILED`, as `_fetched` does with `must`. `read_start`, `resume` and `stop` in `src/asdlc/domain/build.py` do not change: they find the ref as they do in a full clone.

In `tests/conftest.py`, let `clone_of` take extra `git clone` flags and the address to clone from, since `--depth 1` needs the origin as a `file://` address. Its defaults stay as they are.

Tests, each on a `--single-branch` clone and on a `--depth 1` clone:

- `tests/test_task_start.py`: start a task, then `--resume` it in the same clone. It exits 0, the checkout is on the task's branch and the pull request is a draft.
- `tests/test_task_stop.py`: start a task, commit work and stop it. It reaches the outcome a full clone reaches.
- Both files: once more after `main` and the task's branch have each moved on from another clone, so that `--resume` and `stop` have to merge commits the narrow clone did not have.
- Both files: delete the branch on the remote after the narrow clone has had it. `--resume` and `stop` are refused as not started.
- `tests/test_task_start.py`: a `--depth 1 --no-single-branch` clone, and the full `remote` clone, know every branch of the remote after a `task` command, and no longer know one deleted there.

Whether a `--depth 1` clone holds enough history for those merges has not been tried. If the tests show that it does not, the spec's design has no answer for it: stop, and take it back to the spec.

## Risks

- Step 3 is the riskiest. A `--depth 1` clone may not hold the common commit that the merges in `task stop` and `task start --resume` need, and `left` in `read_start`, a count of commits over `origin/main..<branch>`, may read more than the branch's own there. The merge tests of step 3 are what show it.
- Step 2 removes refs. A refspec read too narrowly would only cost a question to the remote, since a ref goes only when the remote says it has no such branch. One read too widely would leave a stale ref, and `task list` would show the task as claimed.
- C1: the design brings into a narrow clone a branch it was not set up to fetch. The spec records that an agent decided in the owner's place that it may, for the one branch of the task named in the command. If a person decides otherwise, the spec changes first and this plan with it.
- Every `task start` and `task stop` now asks the remote about the branch once more, in a full clone too, inside the same 20 seconds.
- The plans of `resume-keeps-local-merge-work` and `refused-push-gives-real-reason` change `read_start`, the start and resume code and these tests, and neither is built on `main` when this is written. The second of them plans a `remote_branch` that also uses `ls-remote`: whichever is built second should share one read of the remote.

## Proof

- R1: the stop test on a `--single-branch` clone in `tests/test_task_stop.py`.
- R2: the `--resume` test on a `--single-branch` clone in `tests/test_task_start.py`, which checks the branch and the draft.
- R3: the stop test on a `--depth 1` clone in `tests/test_task_stop.py`.
- R4: the `--resume` test on a `--depth 1` clone in `tests/test_task_start.py`.
- R5: the test of a full and a shallow every-branch clone in `tests/test_task_start.py`.
- R6: the refusals after a delete in `tests/test_task_start.py` and `tests/test_task_stop.py`, and the deleted branch in `tests/io/test_git.py`.
- R7: the `task list` and `task show` test in `tests/test_cli.py`, and the refspec cases in `tests/domain/test_build.py`.
- All of it: `just check` exits 0.
