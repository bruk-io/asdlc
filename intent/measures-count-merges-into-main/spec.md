---
kind: spec
---
# Spec: Pull requests merged into a branch other than main are counted as merged changes

## Requirements

### R1: A pull request merged into a branch other than `main`, whose work `main` does not hold, is counted as a merged change by no measure

`main` holds a pull request's work when it holds the last commit of the pull request's branch, or the commit GitHub gives for its merge.

### R2: A pull request merged into a branch other than `main`, whose work `main` holds, is counted as a merged change

This is so whether `main` holds the last commit of its branch, its merge commit, or both. The time it is counted at is the time GitHub gives for its merge, as today.

### R3: A pull request merged into `main` is counted as a merged change, as today

## Design

Today `closed_pulls` in `src/asdlc/io/github.py` reads each pull request's merge time and merge commit, and neither the branch it was merged into nor the last commit of its own branch. `src/asdlc/domain/measures.py` takes every pull request with a merge time as merged.

- `closed_pulls` also gives the branch each pull request was merged into (`base.ref`) and the last commit of its branch (`head.sha`).
- `src/asdlc/io/git.py` gains a function that gives the id of every commit a ref holds, merges included. `history` leaves merges out, so it cannot serve.
- `PullRequest` carries the base, the head and the merge commit. `measures` is given the commits `main` holds, as data.
- A function in `domain/measures.py` decides, before any measure is worked out, whether each merged pull request's work reached `main`: its base is `main`, or `main` holds its head or its merge commit. One that did not is handed to every measure as not merged (R1). The others are unchanged (R2, R3).
- `src/asdlc/cli.py` reads the commits of the same ref it reads the history from, and passes them on.

Both commits are asked about because each alone misses a case. On 2026-12-25 this repository's pull requests #17 to #21 were merged into `build/*` branches: `main` held the last commit of each branch and none of their merge commits. A branch merged into another by squash or rebase, when that other branch then reaches `main` by a merge commit, is the other way round.

The answer is as of the run. Work in a stack that has not yet reached `main` is left out, and is counted once it does.

What a measure works out from pull requests that are not merged, such as time to first review and first-pass CI success, does not change.

`tests/domain/test_measures.py` gains the cases for R1 to R3, on plain data. `tests/io/test_git.py` and `tests/io/test_github.py` gain a case for what is newly read. `README.md`, under "Measures and evals", says which merges are counted.

## How each constraint in the intent is met

The intent states no constraint.

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: In a stack that does reach `main`, a pull request's own merge commit is not on `main`'s first-parent line, so its files are not known and, from reading the code, the measure of merged changes matching their plan would skip that intent. Is that part of this intent?
- answer: carried

The code bears out the reading: `merged_files` in `src/asdlc/io/git.py` lists only the merges on `main`'s first-parent line, and `_matches_plan` skips an intent when any of its merged builds has no known files. Neither the intent nor the code says whether that is wanted here. Carried to C1.

## Areas of concern

### C1: An intent built in a stack stays out of "merged diff still matches the plan"
- owner: Bruk Habtu

R2 counts such a pull request as merged, but its files stay unknown, so that one measure still skips its intent. Proposed: leave it out of this intent, since neither outcome asks for it, and capture it as an intent of its own if it matters. The other choice is to add a requirement that the files of such a pull request are read too.

Decided 2026-12-25 by an agent in the owner's place: leave it out of this intent, and capture it as an intent of its own if it matters. Not taken: a requirement that the files of such a pull request are read too.

### C2: Work that reaches `main` only as new commits is left out
- owner: Bruk Habtu

The intent's second outcome asks that work which reached `main` is still counted. When a branch holding a merged pull request is then squashed, rebased or cherry-picked onto `main`, `main` holds neither commit, so R1 leaves that pull request out although its work arrived. Proposed: accept this. asdlc already depends on pull requests being merged with a merge commit, as the README says. The other choice is to match the content of the changes, which is a guess wherever they were edited on the way.

Decided 2026-12-25 by an agent in the owner's place: accept that such work is left out. Not taken: matching the content of the changes.

### C3: What the survival rate makes of an intent's pull request whose work is not on `main`
- owner: Bruk Habtu

`intent-survival` is a share of closed intent pull requests. Under this design one merged into another branch counts as not survived only while `main` does not hold its work, and counts as survived once it does. Work that reaches `main` only by squash, rebase or cherry-pick is C2. Proposed: keep that, since a document is accepted when it is on `main`. The other choice is to leave such a pull request out of the share until then.

Decided 2026-12-25 by an agent in the owner's place: keep it: such a pull request counts as not survived while `main` does not hold its work. Not taken: leaving it out of the share until then.

### C4: In a shallow clone, work that reached `main` can read as not there
- owner: Bruk Habtu

A shallow clone holds only part of `main`, so older pull requests merged into another branch would be left out although their work arrived. Today no measure worked out from pull requests asks what `main` holds, apart from the files of each merge. The intent `shallow-clone-measures-marked-missing` is about marking values that a cut-off history makes wrong, and has no spec. Proposed: leave shallow clones to that intent, and have its spec cover the measures this one makes depend on history.

The intent names no one to decide these, and its author is `asdlc-loop`, so the owner given is the repository's owner.

Decided 2026-12-25 by an agent in the owner's place: shallow clones are left to `shallow-clone-measures-marked-missing`, whose spec covers this in its R8: where a shallow clone hides that `main` holds a pull request's work, the indicators that read merges give no value, and that holds over R2 here. Whichever of the two is built second does that. Not taken: a requirement here, or counting every merge in a shallow clone as today.
