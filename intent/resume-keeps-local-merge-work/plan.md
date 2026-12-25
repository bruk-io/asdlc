---
kind: plan
---
# Plan: task start --resume discards an unpushed local merge commit that carries work

## Files that change

- src/asdlc/io/git.py
- src/asdlc/cli.py
- src/asdlc/domain/build.py
- tests/io/test_git.py
- tests/domain/test_build.py
- tests/test_task_start.py

## Order of work

### Step 1: A resume keeps a local branch that holds a merge commit
- delivers: R1, R2

The whole change is one step: a read, a field and the one decision that uses it. None of them changes what the command does without the others.

- `src/asdlc/io/git.py`: add `holds_merge(root: Path, span: str) -> bool`, next to `commits`. It says whether the range has a merge commit, for example from `git rev-list --count --merges <span>`, and is False when git gives no answer, as `lacks` is. Leave `commits` as it is: `task stop` in `src/asdlc/cli.py` reads it too.
- `src/asdlc/domain/build.py`: add a field to `Found`, `left_merge: bool`, beside the other facts only a resume decides from: the local branch holds a merge commit the remote's `main` lacks. In `resume`, make `replace` true only when `found.left is None`, or when `leftover(found.left, id)` is true and `found.left_merge` is false. `Resume.merge` already follows from `replace`, and `_carry_on` in `src/asdlc/cli.py` already switches to a branch that is not replaced, so neither changes. Say in the docstring of `resume` that a branch with a merge commit is kept. Leave `leftover` and `start` as they are.
- `src/asdlc/cli.py`: in `read_start`, fill `left_merge` with `git.holds_merge` over the range `left` is read from, `f"{main}..{branch}"`, and False when there is no local branch.
- `tests/io/test_git.py`: add a test of `holds_merge` on the `remote` fixture: False for a range with only ordinary commits, True once the branch has a merge commit of a moved `main`, False for a ref that is not there.
- `tests/domain/test_build.py`: add `left_merge=False` to `CLEAR`, and test that `pick_up` with `left_merge=True` and `left` as `()` or `(START,)` keeps the branch (`reuse` true, `replace` false) and has `merge` equal to `behind`.
- `tests/test_task_start.py`: add `left_merge=False` to the `Found` that `test_with_no_remote_a_start_reads_that_there_is_nothing_there` compares with. Add a test that resumes over an unpushed merge: `started` puts the task's branch on the remote; this clone makes its local branch from it; `main` moves on at the remote and is fetched; the local branch merges `origin/main` with `--no-ff --no-commit`, adds `work.py` and commits; the checkout goes back to `main`; then `resume` runs. It exits 0, `work.py` is in the checkout and the merge commit is still in the branch's history.
- `tests/test_task_start.py`: also add a test of a cut-short start where the remote's `main` already holds a merge commit. In this clone, make a side branch from `main` with one commit, merge it into `main` with `--no-ff` and push `main`. Then do as `test_a_branch_left_by_a_start_that_was_cut_short_is_replaced_by_the_remotes` does: make the cut-short local branch from `origin/main`, have `started` put the task's branch on the remote, and run `resume`. It exits 0, the checkout is at the other clone's commit and the cut-short start commit is not in its history.

`README.md` already says that a resume keeps local work, so it does not change.

## Risks

- A local branch that holds a merge commit the remote's `main` lacks, and no other work, is now kept where it was replaced before, even when the merge changes no file of its own. When the remote's branch has more, it is merged into the local one. If the remote's branch was rewritten since, that merge can leave conflicts, which the command prints and leaves to be committed, as it does for any kept branch.
- The riskiest part is the range `holds_merge` reads. If it is wider than `left`'s, a leftover from a cut-short start would be kept wherever `main` has a merge commit, which breaks R2. The existing test of a cut-short start cannot catch this, since the `main` of its `remote` fixture is a single commit, and the domain test is handed `left_merge`. The new cut-short test on a `main` that holds a merge commit does.
- C1: `task start` without `--resume` still does not see the merge commit, and pushes it with the start. The spec records the decision to leave that to an intent of its own, so this work does not change `start`.

## Proof

- R1: in `tests/test_task_start.py`, the new resume over an unpushed merge commit with `work.py` added; in `tests/domain/test_build.py`, the decision with `left_merge=True`; in `tests/io/test_git.py`, the new read on a real repository.
- R2: `test_a_branch_left_by_a_start_that_was_cut_short_is_replaced_by_the_remotes` in `tests/test_task_start.py` and `test_a_branch_a_start_left_is_replaced_by_the_remotes_and_nothing_is_merged` in `tests/domain/test_build.py` still pass; in `tests/test_task_start.py`, the new resume of a cut-short start where the remote's `main` holds a merge commit.
- `just check` exits 0.
