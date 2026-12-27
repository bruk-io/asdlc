---
kind: task
step: 1
delivers: [R1, R2]
size: 3
---
# Task: A resume keeps a local branch that holds a merge commit

## What to build

Step 1 of `intent/resume-keeps-local-merge-work/plan.md`, the whole of it.

`asdlc task start --resume` can replace a local task branch that holds unpushed work inside a merge commit. `read_start` in `src/asdlc/cli.py` fills `Found.left` from `git.commits`, which lists a range with `--no-merges`, so `leftover` in `src/asdlc/domain/build.py` does not see the merge commit and `resume` replaces the branch.

- `src/asdlc/io/git.py`: add `holds_merge(root: Path, span: str) -> bool`, next to `commits`. It says whether the range has a merge commit, for example from `git rev-list --count --merges <span>`, and is False when git gives no answer, as `lacks` is. Leave `commits` as it is: `task stop` in `src/asdlc/cli.py` reads it too.
- `src/asdlc/domain/build.py`: add a field to `Found`, `left_merge: bool`, beside the other facts only a resume decides from: the local branch holds a merge commit the remote's `main` lacks. In `resume`, make `replace` true only when `found.left is None`, or when `leftover(found.left, id)` is true and `found.left_merge` is false. `Resume.merge` already follows from `replace`, and `_carry_on` in `src/asdlc/cli.py` already switches to a branch that is not replaced, so neither changes. Say in the docstring of `resume` that a branch with a merge commit is kept. Leave `leftover` and `start` as they are.
- `src/asdlc/cli.py`: in `read_start`, fill `left_merge` with `git.holds_merge` over the range `left` is read from, `f"{main}..{branch}"`, and False when there is no local branch. A wider range would keep a leftover from a cut-short start wherever `main` has a merge commit.
- `tests/io/test_git.py`: add a test of `holds_merge` on the `remote` fixture: False for a range with only ordinary commits, True once the branch has a merge commit of a moved `main`, False for a ref that is not there.
- `tests/domain/test_build.py`: add `left_merge=False` to `CLEAR`, and test that `pick_up` with `left_merge=True` and `left` as `()` or `(START,)` keeps the branch (`reuse` true, `replace` false) and has `merge` equal to `behind`.
- `tests/test_task_start.py`: add `left_merge=False` to the `Found` that `test_with_no_remote_a_start_reads_that_there_is_nothing_there` compares with. Add a test that resumes over an unpushed merge: `started` puts the task's branch on the remote; this clone makes its local branch from it; `main` moves on at the remote and is fetched; the local branch merges `origin/main` with `--no-ff --no-commit`, adds `work.py` and commits; the checkout goes back to `main`; then `resume` runs. It exits 0, `work.py` is in the checkout and the merge commit is still in the branch's history.
- `tests/test_task_start.py`: also add a test of a cut-short start where the remote's `main` already holds a merge commit. In this clone, make a side branch from `main` with one commit, merge it into `main` with `--no-ff` and push `main`. Then do as `test_a_branch_left_by_a_start_that_was_cut_short_is_replaced_by_the_remotes` does: make the cut-short local branch from `origin/main`, have `started` put the task's branch on the remote, and run `resume`. It exits 0, the checkout is at the other clone's commit and the cut-short start commit is not in its history.

`README.md` already says that a resume keeps local work, so it does not change.

`task start` without `--resume` is not changed. The spec's area of concern C1 records that it is left to an intent of its own.

## Done when

- A resume over a local branch with an unpushed merge commit that adds `work.py` exits 0, with `work.py` in the checkout and the merge commit still in the branch's history, and a test in `tests/test_task_start.py` shows it.
- A resume of a cut-short start still puts the branch at the remote's commit when the remote's `main` holds a merge commit, and a new test in `tests/test_task_start.py` shows it.
- A test in `tests/domain/test_build.py` shows that with `left_merge=True` a resume keeps a branch whose `left` is empty or only the start commit.
- A test in `tests/io/test_git.py` shows `holds_merge` False for ordinary commits, True for a merge commit and False for a ref that is not there.
- `test_a_branch_left_by_a_start_that_was_cut_short_is_replaced_by_the_remotes` and `test_a_branch_a_start_left_is_replaced_by_the_remotes_and_nothing_is_merged` still pass.
- `git.commits`, `leftover` and `start` are unchanged.
- `just check` exits 0.
