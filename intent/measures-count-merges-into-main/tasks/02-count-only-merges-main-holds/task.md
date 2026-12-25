---
kind: task
step: 2
delivers: [R1, R2, R3]
depends: [01-read-base-head-commits]
size: 3
---
# Task: Count a merge only when its work reached main

## What to build

Step 2 of the plan. It uses what task `01-read-base-head-commits` reads: `base.ref` and `head.sha` at the end of each row of `closed_pulls` in `src/asdlc/io/github.py`, and `commit_ids(root, ref)` in `src/asdlc/io/git.py`.

- `src/asdlc/domain/measures.py`: `PullRequest` gains `base` (default `"main"`), `head` and `merge` (default `""`), after `files`. `measures` gains the commits `main` holds, as a set of ids, empty by default. Before any measure is worked out, a new function hands on each pull request unchanged when it is not merged, when its base is `main`, or when the set holds its `head` or its `merge`. Every other one is handed on with `merged` as `None`. All the measures that take pull requests take its result, so none needs a rule of its own. `first_ready_commit` does not read `merged` and stays as it is.
- `src/asdlc/cli.py`: `_closed` fills `base`, `head` and `merge` (the merge commit it already reads). `_measures` calls `git.commit_ids(root, ref)`, with the ref it gives `git.history`, and passes the result to `measures`.
- `tests/domain/test_measures.py`, on plain data: the cases listed under "Done when".
- `tests/test_cli.py`: one run of `measure show merged-per-week` on a real repository with a `gh` stand-in that gives two pull requests merged into a branch other than `main`, one whose head `main` holds and one whose commits it does not. This checks that the command passes on what it reads.
- `README.md`, under "Measures and evals": say that a pull request merged into a branch other than `main` is counted as merged only when `main` holds the last commit of its branch or its merge commit, as of the run.

Shallow clones depend on what is on `main` when this task starts. If the intent `shallow-clone-measures-marked-missing` has been built by then, that is, `measures` is already told whether the clone is shallow, this task also does that spec's R8, which it leaves to whichever of the two is built second: in a shallow clone, when a merged pull request would be left out as above, each indicator that reads when a pull request was merged has no value, and its note says that the clone is shallow. It is decided in `src/asdlc/domain/measures.py`, with a case in `tests/domain/test_measures.py`, and it holds over R2 here (area of concern C4 in the spec). If it has not been built, there is nothing to do for it: its own build does it.

## Done when

- A case in `tests/domain/test_measures.py` shows that a pull request merged into another branch, with neither its head nor its merge commit held, is counted by none of the measures that read a merge.
- Cases there show that one with only its head held, only its merge commit held, and both, is counted at the time of its merge.
- A case there shows that one merged into `main` with neither commit held is counted.
- The run in `tests/test_cli.py` lists the pull request whose head `main` holds, and not the other.
- `README.md`, under "Measures and evals", says which merges are counted.
- When `measures` was already told whether the clone is shallow as this task started, a case in `tests/domain/test_measures.py` shows that the indicators that read merge times have no value in a shallow clone where a merged pull request would be left out.
- `just check` exits zero.
