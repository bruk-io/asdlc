---
kind: task
step: 1
delivers: [R12]
size: 2
---
# Task: A fetch that loses to another worktree is tried again

## What to build

Step 1 of the plan, which delivers R12. In `src/asdlc/io/git.py`, `fetch` runs `git fetch --prune origin` again when git exits non-zero, three tries in all. The tries share the one `limit`: each gets what is left of it as its `timeout`, and a try that reaches the limit is not tried again. It still returns true or false, so its callers in `src/asdlc/cli.py` do not change.

In `tests/io/test_git.py`, add two tests on the `remote` fixture, with `second_clone` (from `tests/conftest.py`) moving `main` and a `reference-transaction` hook in the clone that refuses the update of `origin/main`: one where it refuses once, one where it refuses every time.

## Done when

- A test shows `fetch` returns true when the update is refused once.
- A test shows `fetch` returns false when the update is refused every time.
- The tries share `limit`, and a try that reaches it is not tried again.
- `test_a_fetch_gives_up_at_its_limit` is unchanged and passes.
- Nothing under `src/asdlc` other than `io/git.py` changed.
- `just check` passes.
