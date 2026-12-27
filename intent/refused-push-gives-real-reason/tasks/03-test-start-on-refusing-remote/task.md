---
kind: task
step: 3
delivers: [R3]
depends: [02-decide-reason-after-refused-push]
size: 2
---
# Task: Run a start against a remote that refuses it

## What to build

Step 3 of the plan (R3). It needs the reason from step 2: after a refused push, when the remote has no such branch, `asdlc task start` says that the remote refused the push and that the task is not started.

In `tests/test_task_start.py`, add a test on the `remote` and `gh` fixtures with a `pre-receive` hook in `origin(remote) / "hooks"` that prints a line of its own to stderr and exits 1. Take `everything(remote, gh)` before the start. Check with `failed` that the output holds the hook's line and the reason that the remote refused the push, and check that it does not say `another start claimed`. Then check that `everything(remote, gh)` is as before, the checkout is on `main`, `branches(remote)` holds no task branch, the remote has no such branch and `opened(gh)` is empty.

No change to the code is expected: a failed start is already put back. If the test shows otherwise, fix it in `src/asdlc/cli.py`.

## Done when

- A test in `tests/test_task_start.py` runs a start against a remote whose `pre-receive` hook refuses it, and finds the hook's line and the remote-refused reason on stderr, exit status 1, and no `another start claimed`.
- The same test finds the checkout on `main` and unchanged, no local or remote task branch, and no pull request opened.
- `just check` exits 0.
