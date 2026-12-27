---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Ask the remote for one branch

## What to build

Step 1 of the plan, groundwork for the task that words a refused `asdlc task start` push.

In `src/asdlc/io/git.py`, add `remote_branch(root: Path, branch: str) -> str | None` beside `push_claim`. It runs `git ls-remote origin refs/heads/<branch>` and gives three answers: the branch's commit, `""` when the remote has no such branch, and `None` when git exits with anything but 0, which is when the remote could not be asked. Take only the line whose ref is exactly `refs/heads/<branch>`, since `ls-remote` patterns also match the end of a longer ref. Run it as `push_claim` runs git, with `stdin=subprocess.DEVNULL` and `GIT_TERMINAL_PROMPT=0`, so it never asks for credentials. It does not read `refs/remotes/origin`.

In `tests/io/test_git.py`, on the `remote` fixture, test the answers. For a remote that cannot be asked, set the remote URL to a folder that does not exist, as `test_a_push_to_a_remote_that_is_gone_says_so_and_answers_nothing` does.

`io` decides nothing and imports nothing from `domain`. Nothing calls the function yet.

## Done when

- `git.remote_branch` gives the commit of a branch that is on the remote, `""` for one that is not, and `None` for a remote that cannot be asked, each shown by a test in `tests/io/test_git.py`.
- A test shows that a branch another clone pushed, which this clone has not fetched, is found.
- `just check` exits 0.
