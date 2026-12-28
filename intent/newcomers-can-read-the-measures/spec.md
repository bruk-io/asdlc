---
kind: spec
policies: []
---
# Spec: Someone new can start using asdlc and read its measures

## Requirements

### R1: The README has a quickstart that names what has to be in place before its first step

It names uv, Claude Code 2.1.295 or later, `gh` signed in, a GitHub remote named `origin` whose `main` has a commit, and a setting on GitHub that requires a pull request to change `main`.

### R2: Following the quickstart's steps in order, in a new repository that meets R1, installs the plugin, takes a first intent to a merge on `main` and runs `asdlc measure list`

No step is needed that the quickstart leaves out, and each command in it works as written.

### R3: The quickstart says which measures have a value after that first merge, and they do

It names at least `time-to-intent`, `intent-survival` and `gate-waiting`, and says that the pull request is merged with a merge commit.

### R4: In a repository with no remote named `origin`, each measure worked out from pull requests has no number, and its note says there is no GitHub remote named `origin`

The measures are those `measure list` works out from pull requests: `intent-survival`, `first-pass-merges`, `plan-to-merge`, `rework-cycles`, `diff-matches-plan`, `time-to-first-merge`, `merged-per-week`, `first-pass-ci`, `review-time`, `first-review` and `gate-waiting`. In a shallow clone, `diff-matches-plan` still says the clone is shallow (`shallow-clone-measures-marked-missing.R2`).

### R5: Where `gh` finds no GitHub host among the repository's remotes, those measures have no number and the same note as in R4

### R6: When there is a GitHub remote and GitHub does not give what is asked, the note is still `GitHub did not answer`

### R7: The value of `eval-pass-rate` is the share that passed of the runs each case had in the latest suite that holds a line of it

- replaces: measure-and-eval-pass-rates-agree.R2

A suite is what one `asdlc eval start` came to, and the latest suite is the one that began last. The count beside the value is the number of runs it is the share of. For a record that holds one suite, runs skipped after a refusal included, the value is the one `asdlc eval show` gives.

### R8: The value of `eval-pass-rate` counts a run a suite was asked for and has no line for, as not passed, when that suite is the latest one of at least one case

- replaces: measure-and-eval-pass-rates-agree.R1

Such a run was skipped after a refusal, or was not reached.

### R9: `asdlc measure show <name>` prints the changes a value was worked out from, and for `eval-pass-rate` every run in the record, those with no line included

- replaces: measuring-asdlc.R3

So `measure show eval-pass-rate` can print more lines than the count beside the value.

## Design

**Quickstart.** `README.md` gains a `## Quickstart` section above `## The chain`, short, linking to the sections that already explain the rest. Its steps: install the plugin with the command under `## Install`; start a new session in the repository; describe a problem, which loads `capturing-intent`; review the pull request and merge it with a merge commit; fetch; ask the session to run `asdlc measure list`, which is on the session's `PATH`. The README's bullet on `eval-pass-rate` under `## Measures and evals` is rewritten to match R7 to R9.

**No GitHub remote.** `_closed` in `src/asdlc/cli.py` returns None both with no `origin` and when GitHub did not answer, and `measures` in `src/asdlc/domain/measures.py` words both as `GitHub did not answer`.

- `src/asdlc/io/github.py`: the listing of closed pull requests hands back the program's error text when it fails.
- `src/asdlc/domain/measures.py`: a function takes whether there is an `origin` and that text, and gives the note. `measures` is told the note to use when it has no pull requests. The error gh prints for remotes it does not know holds `none of the git remotes configured for this repository point to a known GitHub host` (seen with gh 2.102.0). A check run that cannot be read still says `GitHub did not answer`.
- `src/asdlc/cli.py`: `_closed` and `_measures` pass these through.

**Pass rate.** Nothing is added to the record.

- `src/asdlc/domain/evals.py`: beside `counted`, a function gives the runs the value is over (R7, R8). Suites are ordered by when they began.
- `src/asdlc/domain/measures.py`: a `Measure` can hold runs to show beyond those behind its value. `since` filters both, so `--since` keeps those of the value's runs, and lists those of all runs, that ended on or after the day.
- `src/asdlc/cli.py`: `_measures` passes both, and `measure_show` prints every run for `eval-pass-rate`. The lines are not marked as counted or not.
- `asdlc eval show` and `asdlc eval start` are not changed.

On the record in this repository's main checkout on 2026-12-28, the value goes from 38% (6 of 16) to 80% (4 of 5).

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A run that did not pass still counts as not passed. | R7 and R8: among the runs the value is over, a failed, refused, not-run or unreached run counts as not passed. R9 and `eval show` keep every earlier one in sight. An earlier suite's run leaves the value, see C1. A run a suite never reached is not in the record by case, so an older pass of that case can show once the suite's other cases are run again, see C2 |
| A measure with no value never prints a made-up number. | R4, R5 and R6: a measure with no pull requests to read has a note and no number. With no eval run recorded, `eval-pass-rate` has none, as today |

## Open questions from intent

### Q1: Which runs should the eval pass rate be over?
- answer: answered

Over each case's runs in the latest suite that holds it (R7), with the runs of R8. Decided by the agent that wrote this spec, under the owner's delegation of decisions. The latest suite alone would not do: `asdlc eval start <name>` runs one case, so the value would be that one case's. In this repository's record the latest run of each of the five cases gives the 4 of 5 the intent speaks of.

## Areas of concern

### C1: Running a failed case again until it passes raises the value
- owner: Bruk Habtu

An earlier failed run leaves the value once its case is run again. The constraint that a run which did not pass still counts as not passed could be read to forbid that, and then no choice of runs short of all of them would meet it. Decided under delegation: the value says how the agent does now, and every run stays in `measure show eval-pass-rate` and `eval show`. The value does not say how often a case fails; `--runs` is how to measure that.

### C2: Some old results keep counting
- owner: Bruk Habtu

A run with no line names no case. So a suite's skipped runs count until every case it has a line for has been run again, even when the refused case already has (R8). A run a suite never reached is not in the record by case either, so once every case that suite has a line for has been run again, it no longer counts, and an older pass of its case can show in the value. A case deleted from `.asdlc/evals/` keeps its latest runs in the value. Decided under delegation: accept all three, and change neither the record nor its format. Counting skipped runs longer and keeping a deleted case's runs err toward keeping what was recorded. The older pass showing again does not, and telling it apart would need each line, or the record, to name the cases a suite was asked for.

### C3: The note for a remote gh does not know rests on gh's wording
- owner: Bruk Habtu

A later gh may word the error differently, and the note would fall back to `GitHub did not answer`. A GitHub Enterprise host that `gh` is not signed in to prints the same error, so its note would say there is no GitHub remote when the fix is `gh auth login`. Decided under delegation: accept both. The test of R5 pins the text.

### C4: Nothing keeps the quickstart working
- owner: Bruk Habtu

`just check` cannot follow it: it needs a new GitHub repository, a session and a model. Requiring a pull request on a private repository may also not be offered on every GitHub plan, which was not checked. Decided under delegation: the plan's proof for R2 is one walk through by a person, and the pull request says when none was done.

### C5: A declared policy could not be read
- owner: Bruk Habtu

`claudecode-authoring:authoring-mods`, owned by Bruk Habtu, is in `asdlc policy list` and could not be loaded in the session that wrote this spec (`Unknown skill`), so it was not applied. The design touches no mod or hooks module. Decided under delegation: go on without it.
