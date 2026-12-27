---
kind: task
step: 1
delivers: []
size: 3
---
# Task: Ask the remote about named branches, and bring one in

## What to build

Step 1 of `intent/narrow-clone-sees-task-branch/plan.md`: groundwork in `src/asdlc/io/git.py` for the two tasks after this one. Nothing calls it yet.

The background is in the intent and the spec beside the plan. In a single-branch or `--depth 1` clone, `git fetch --prune origin` (`fetch` in that file) brings no ref for a task's branch, so asdlc reads a started task as not on the remote.

Add four functions. Each one that reaches the remote takes the seconds it has left as `limit`, and runs git as `fetch` does where credentials are concerned: `stdin=subprocess.DEVNULL`, `GIT_TERMINAL_PROMPT=0` and `start_new_session=True`. A timeout or a non-zero exit is a failure. `fetch` itself is not changed.

- `remote_heads(root, names, limit) -> frozenset[str] | None`: run `git ls-remote origin refs/heads/<name> ...` and give those of `names` the remote has, or None when it gave no answer. Match each printed ref in full, since an `ls-remote` pattern also matches the end of a longer ref. With no names, give an empty set and start no process: `ls-remote` with no pattern lists everything. `ls-remote` prints what it found on stdout, so unlike `fetch` this one has to read it. The limit must still hold when git has started a helper that keeps a pipe open, for example by writing to a temporary file.
- `drop_remote_ref(root, branch) -> bool`: delete `refs/remotes/origin/<branch>` with `git update-ref -d`. A ref that is not there is no failure.
- `fetch_branch(root, branch, limit) -> bool`: ask `remote_heads` about the branch. When the remote has it, run `git fetch origin +refs/heads/<branch>:refs/remotes/origin/<branch>`. When the remote says it has none, call `drop_remote_ref`. When it gives no answer, or the fetch fails, give False. The two calls share `limit`.
- `fetch_refspecs(root) -> tuple[str, ...]`: every value of `remote.origin.fetch`, from `git config --get-all`.

`io` imports nothing from `domain`, and these functions decide nothing about tasks. The intent `refused-push-gives-real-reason` plans a `remote_branch` that also uses `ls-remote`: if it is on `main` when this is built, share one read of the remote.

## Done when

- `src/asdlc/io/git.py` has `remote_heads`, `drop_remote_ref`, `fetch_branch` and `fetch_refspecs` with the signatures above, and `fetch` is unchanged.
- A test in `tests/io/test_git.py`, on a `--single-branch` clone of the `remote` fixture's origin, shows `fetch_branch` bringing in a branch that another clone pushed.
- A test there shows that after that branch is deleted on the remote, `fetch_branch` leaves no ref of it.
- A test there shows that with the remote's URL set to a folder that does not exist, `fetch_branch` gives False and keeps the ref.
- A test there shows that `remote_heads` does not take `refs/heads/x/task/claims/01-endpoint` for `task/claims/01-endpoint`.
- A test there shows that the clone's `remote.origin.fetch` is as it was.
- `just check` exits 0.
