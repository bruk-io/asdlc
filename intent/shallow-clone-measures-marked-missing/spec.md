---
kind: spec
---
# Spec: Commit-based measures print wrong numbers in a shallow clone with no warning

## Requirements

### R1: In a shallow clone, `asdlc measure list` gives no value for the six indicators that depend on the commit history

They are `time-to-intent`, `intent-churn`, `intent-to-spec`, `spec-rework`, `diff-matches-plan` and `repeated-mistakes`. Each shows `-` and a count of 0, and with `--json` a `value` of `null`.

### R2: In a shallow clone, the note of each of those six says that the clone is shallow

### R3: In a shallow clone, `asdlc measure list --since <date>` gives no value for those six either, and their notes still say that the clone is shallow

This holds also when the clone holds every commit made since that date.

### R4: In a shallow clone, `asdlc measure show` for one of those six lists no change

### R5: In a shallow clone, `asdlc measure show` for one of those six says on stderr that the clone is shallow, without `-v`

### R6: In a shallow clone, every other indicator has the same value and note as in a full clone, except as R8 says

For the same `main`, the same answers from GitHub and the same eval record.

### R7: In a full clone, this work changes no indicator's value or note

### R8: In a shallow clone, when a merged pull request would be left out because `main` as the clone holds it has neither of its commits, every indicator that reads when a pull request was merged gives no value, and its note says that the clone is shallow

The two commits are the last one of its branch and its merge commit. Only `measures-count-merges-into-main` leaves a merged pull request out this way, so until that is built there is nothing for this to do.

## Design

A clone is shallow when `git rev-parse --is-shallow-repository` says so, whatever its depth. asdlc does not try to work out whether the history that is missing would have changed a value.

- `src/asdlc/io/git.py` gains a function that says whether the repository is shallow.
- `src/asdlc/domain/measures.py`: `measures` is told whether the clone is shallow. When it is, each of the six indicators of R1 is a `Measure` with no changes behind it and `missing` saying that the clone is shallow. Because `since` returns a measure that is already missing as it is, `--since` needs nothing more. The reason for the clone comes before any other, so `diff-matches-plan` gives it even when GitHub did not answer.
- `src/asdlc/cli.py`: `_measures` reads it through `io` and passes it on. `measure show` prints the reason as a warning on stderr when the clone is why there is no value. Today it prints a reason only with `-v`.
- `src/asdlc/presentation/text.py` and `data.py` need no change: both already give a measure's note.
- `README.md` says under "Measures" that these six have no value in a shallow clone.
- Tests: the decision on plain data in `tests/domain`, what git answers for a shallow and a full clone in `tests/io/`, and one run of the command in a shallow clone.

Whichever of this and `measures-count-merges-into-main` is built second also does R8, in `domain/measures.py`.

asdlc does not complete the history, and its fetch stays as it is (C1).

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| In a full clone, every measure has the same value as today. | R7: nothing changes unless git says that the clone is shallow |
| A measure that does not depend on the commit history still has its value in a shallow clone. | R6 |

## Open questions from intent

### Q1: Is each affected value to be shown as missing, or is the history to be completed first?
- answer: carried

The intent does not say, and the code does not settle it. Carried to C1.

### Q2: Which measures depend on the commit history, including whether diff-matches-plan does?
- answer: answered

From the code. Six do, and `diff-matches-plan` is one.

- `time-to-intent`, `intent-churn`, `intent-to-spec`, `spec-rework` and `repeated-mistakes` are worked out in `measures` from the commits `git.history` lists.
- `diff-matches-plan` takes the files of each merged build from `git.merged_files`, and which tasks are done from the merge subjects `git.merge_subjects` lists. A merge the clone does not hold drops an intent from the value.
- `eval-pass-rate` is worked out from the eval record. The rest that have a value are worked out from what GitHub keeps about pull requests, or have none for a reason of their own.

A run on 2026-12-25 of `asdlc measure list` in a `--depth 1` clone and in a full one, with `main` at 112882b, differed in those six and no other.

## Areas of concern

### C1: Nobody has said whether a shallow clone shows the values as missing or completes its history
- owner: asdlc-loop

The proposal is to show them as missing. Measuring then brings nothing into a clone that its owner chose to make shallow. Completing the history would fetch all of it, need the remote to be reachable, and change the clone.

If the history is to be completed instead, R1 to R5 and the design have to change, and the spec would have to say what is shown when the history cannot be fetched.

Decided 2026-12-25 by an agent in the owner's place: show the values as missing. Not taken: completing the history.

### C2: Requirements in force say that these indicators have values
- owner: asdlc-loop

`measuring-asdlc.R4`, `measuring-asdlc.R5` and `measuring-asdlc.R6` say that these indicators have values, and R1 here gives them none in a shallow clone. As written, both cannot hold there. The proposal is to leave them in force and replace none: they hold where the history is whole, and `measuring-asdlc.R1` already allows an indicator to give why it has no value.

Decided 2026-12-25 by an agent in the owner's place: leave `measuring-asdlc.R4` to `R6` in force and replace none: they hold where the history is whole. Not taken: replacing them with requirements that name the shallow clone.
