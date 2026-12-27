---
kind: plan
---
# Plan: Pull requests merged into a branch other than main are counted as merged changes

## Files that change

- src/asdlc/io/github.py
- src/asdlc/io/git.py
- src/asdlc/domain/measures.py
- src/asdlc/cli.py
- README.md
- tests/io/test_github.py
- tests/io/test_git.py
- tests/domain/test_measures.py
- tests/test_cli.py

## Order of work

### Step 1: Read the base branch, the last commit and what main holds

Groundwork for step 2, which decides with what this reads. No measure changes yet.

- `src/asdlc/io/github.py`: `closed_pulls` also gives the branch each pull request was merged into (`base.ref`) and the last commit of its own branch (`head.sha`). Add both to the end of `ClosedRow` and its comment. A row without either is no answer (`None`), as a row without `head.ref` is today.
- `src/asdlc/io/git.py`: add `commit_ids(root, ref)`, which gives the id of every commit the ref holds, merges included, as a `frozenset[str]`, from `git rev-list`. `history` leaves merges out, so it cannot serve.
- `src/asdlc/cli.py`: `_closed` unpacks the longer row.
- `tests/io/test_github.py`: `PULLS` gives `base` and `head.sha`, and `test_closed_pull_requests_are_plain_rows` expects them.
- `tests/io/test_git.py`: a case on a repository with a merge: `commit_ids` of `main` holds the merge commit and the merged branch's last commit, and does not hold a commit of a branch that was not merged.
- `tests/test_cli.py`: the closed pull request that `_github_with_check_runs` prints gives `"base": {"ref": "main"}` and a `head.sha`, or the command would get no answer from it.

### Step 2: Count a merge only when its work reached main
- delivers: R1, R2, R3

- `src/asdlc/domain/measures.py`: `PullRequest` gains `base` (default `"main"`), `head` and `merge` (default `""`), after `files`. `measures` gains the commits `main` holds, as a set of ids, empty by default. Before any measure is worked out, a new function hands on each pull request unchanged when it is not merged, when its base is `main`, or when the set holds its `head` or its `merge`. Every other one is handed on with `merged` as `None`. All the measures that take pull requests take its result, so none of them needs a rule of its own. `first_ready_commit` does not read `merged` and stays as it is.
- `src/asdlc/cli.py`: `_closed` fills `base`, `head` and `merge`. `_measures` calls `git.commit_ids(root, ref)`, with the ref it gives `git.history`, and passes the result to `measures`.
- `tests/domain/test_measures.py`, on plain data: a pull request merged into another branch with neither commit held is counted by none of the measures that read a merge (R1); one with only its head held, only its merge commit held, and both, is counted at the time of its merge (R2); one merged into `main` with neither held is counted (R3).
- `tests/test_cli.py`: one run of `measure show merged-per-week` on a real repository with a `gh` stand-in that gives two pull requests merged into a branch other than `main`, one whose head `main` holds and one whose commits it does not. Only the first is listed. This checks that the command passes on what it reads.
- `README.md`, under "Measures and evals": say that a pull request merged into a branch other than `main` is counted as merged only when `main` holds the last commit of its branch or its merge commit, as of the run.

If `shallow-clone-measures-marked-missing` has been built by the time this step starts, that is, `measures` is already told whether the clone is shallow, this step also does its R8, which that spec leaves to whichever of the two is built second: in a shallow clone, when a merged pull request would be left out as above, each indicator that reads when a pull request was merged has no value, and its note says that the clone is shallow. It is decided in `domain/measures.py`, with a case in `tests/domain/test_measures.py`, and it holds over R2 here (C4). When it has not been built, there is nothing to do for it: its own build does it.

## Risks

- Step 2 is the riskiest: it changes what every measure that reads a merge is given, so a wrong rule changes many values at once. A set of commits that was never passed on would leave out every pull request merged into another branch, which the run in `tests/test_cli.py` is there to catch.
- Stand-ins for GitHub that give no `base` or `head.sha` get no answer after step 1. Any added to the tests since this plan was written needs both.
- C1: an intent built in a stack is counted as merged and still skipped by "merged diff still matches the plan", because the files of its merges are not known. This plan does not change that.
- C2: work that reaches `main` only by squash, rebase or cherry-pick is left out.
- C3: an intent's pull request merged into another branch counts as not survived while `main` does not hold its work.
- C4: in a shallow clone, work that reached `main` can read as not there. See the end of step 2.

## Proof

- R1: the case in `tests/domain/test_measures.py` with neither commit held, and the run in `tests/test_cli.py`, where that pull request is not listed.
- R2: the three cases in `tests/domain/test_measures.py` (head held, merge commit held, both), and the same run, where the pull request whose head `main` holds is listed.
- R3: the case in `tests/domain/test_measures.py` for a pull request merged into `main`, and the measure tests there now, which keep passing.
- All of it: `just check` exits zero.
