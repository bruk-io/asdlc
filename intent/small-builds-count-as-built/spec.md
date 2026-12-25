---
kind: spec
---
# Spec: A small intent's requirements show as built once its change is merged

## Requirements

### R1: A small intent's requirements are listed as built once its change is merged

`asdlc requirement list` gives `built` for every requirement in the intent's spec when the intent has no task and `change/<slug>` has been merged into `main`. `asdlc requirement show` says the same.

### R2: A merged change that brought only documents does not count as built

When every file a `change/<slug>` merge brought is under `intent/`, such as the plan alone, the intent's requirements read as they did before the merge.

### R3: A change that is not merged leaves its requirements as they were

While `change/<slug>` exists, or its pull request is open or closed without a merge, the requirements read `planned` or `approved`, as now.

### R4: A small intent whose change is merged is listed at the stage built

`asdlc intent list` and `asdlc intent show` give `built` for an intent whose requirements read `built` under R1.

### R5: An intent with tasks is worked out as now

With one task or more, a merge of `change/<slug>` changes neither the progress of the intent's requirements nor its stage.

## Design

Whether a change is merged is read from git each time it is asked for, as whether a task is done is. Nothing is stored.

- `src/asdlc/io/git.py` gives, for each merge commit on `main`'s first-parent line, its subject and the files it brought in or removed. `merge_subjects` and `merged_files` there each give half of this today.
- `src/asdlc/domain/tasks.py` takes those pairs and returns the slugs of the intents whose change is merged: a subject `merged_branches` reads as `change/<slug>`, with at least one file that is not under `intent/` (R1, R2). `_stage` gives `built` for such an intent when it has no task (R4), and keeps its present order when it has one (R5). A closed intent still reads as `closed`, which comes ahead of `built` (`ending-an-intent.R9`).
- `src/asdlc/domain/requirements.py`: `requirements` takes those slugs beside `done`, and `_progress` gives `built` for a requirement of such an intent only when the intent has no task file at all, not merely when no task delivers that requirement (R1, R5).
- `src/asdlc/cli.py` reads the merges through `git` and hands the slugs to both, in `_requirements` and in `intent list` and `intent show`.
- `README.md` says what makes a small intent read as built.

Only a merge commit whose subject names the branch is seen. A squash or rebase merge is not, which is already so for tasks.

A check against this repository: PR #114 merged `change/remote-session-task-start` with code and tests, so `remote-session-task-start.R1` to `R8` read `built` with no document changed.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| An intent with tasks is worked out as now. | R5 |
| No state is written into a file. | The design: the merges are read from git each time, and no command writes anything |

## Open questions from intent

### Q1: What shows that a change built every requirement and not only part of them?
- answer: carried

Carried to C1, where it is decided: the merge is taken at its word. Neither the intent nor the code answers it. Lint makes a plan's steps deliver every requirement, which shows what the change set out to build and not what it built.

## Areas of concern

### C1: A change that built only part of its spec would be listed as having built all of it
- owner: Bruk Habtu

Nothing asdlc records says how much of a spec a change built. The guard lets a `change/<slug>` branch hold any part of the work, and R2 only rules out a merge with nothing but documents. So R1 takes the merge at its word: a partial change marks every requirement `built`. The same holds for a requirement added to the spec after the change was merged.

**Decided 2026-12-25 by an agent in the owner's place:** accept this.

Reason: the intent's outcome is that the requirements are listed as built after the change is merged, and merging it is a person's decision that it is what was wanted. Whoever merges a small change checks it against the spec's requirements. This changes what `requirement list` and `intent list` show, and nothing a guard or a gate judges.

Not taken: having the change declare what it built, which is a new record the intent does not ask for; and counting only the requirements in the spec at the merge, a larger change that can be made if a later requirement is met.

### C2: The intent's outcome names requirements, and this spec also changes `intent list`
- owner: Bruk Habtu

R4 goes past the proposed outcome, which speaks only of requirements. The intent names whoever reads `intent list` to see what is left as affected, and without R4 a finished small intent would stay at `plan` there.

**Decided 2026-12-25 by an agent in the owner's place:** keep R4.

Reason: without it a finished small intent stays at `plan` in `intent list`, and the intent names its readers as affected.

Not taken: deleting R4 and the `_stage` change.
