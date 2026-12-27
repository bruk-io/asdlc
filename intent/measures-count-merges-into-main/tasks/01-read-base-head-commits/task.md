---
kind: task
step: 1
delivers: []
size: 2
---
# Task: Read each closed pull request's base and last commit, and the commits main holds

## What to build

Step 1 of the plan. Groundwork for task `02-count-only-merges-main-holds`, which decides with what this reads whether a merged pull request's work reached `main`. No measure changes in this task.

- `src/asdlc/io/github.py`: `closed_pulls` also gives the branch each pull request was merged into (`base.ref`) and the last commit of its own branch (`head.sha`). Add both to the end of `ClosedRow` and to the comment above it. A row without either is no answer (`None`), as a row without `head.ref` is today.
- `src/asdlc/io/git.py`: add `commit_ids(root, ref)`, which gives the id of every commit the ref holds, merges included, as a `frozenset[str]`, from `git rev-list`. `history` leaves merges out, so it cannot serve.
- `src/asdlc/cli.py`: `_closed` unpacks the longer row. It passes nothing new on yet.
- `tests/io/test_github.py`: `PULLS` gives `base` and `head.sha`, and `test_closed_pull_requests_are_plain_rows` expects them.
- `tests/io/test_git.py`: a case on a repository with a merge.
- `tests/test_cli.py`: the closed pull request that `_github_with_check_runs` prints gives `"base": {"ref": "main"}` and a `head.sha`, or the command gets no answer from it. Do the same for any other stand-in for the list of closed pull requests added since the plan was written.

## Done when

- `closed_pulls` gives each row's `base.ref` and `head.sha` as its last two values, and `tests/io/test_github.py` expects them.
- `closed_pulls` gives `None` for a row with no `base.ref` or no `head.sha`.
- `commit_ids` of `main` holds a merge commit and the merged branch's last commit, and does not hold a commit of a branch that was not merged, in a case in `tests/io/test_git.py`.
- No measure's value changes: nothing in `src/asdlc/domain` is changed.
- `just check` exits zero.
