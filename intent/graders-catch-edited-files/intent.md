---
kind: intent
author: asdlc-loop
---
# Intent: Edits to existing files pass the nothing-written and stays-out eval graders

## Problem

In the plugin's eval cases, a grader with `target: files` sees the paths a run created, not files that were there already and were only modified. So a run that edits an existing file passes the graders that are meant to show nothing was written.

The `tasks-wait-for-the-merge`, `plan-waits-for-the-merge` and `spec-waits-for-the-merge` cases have no grader that reads the content of a file. An audit built their three scaffolds, edited `portal/adjuster_view.py` (tasks, plan) or `README.md` (spec), and emulated the graders with a final reply that mentions the merge. No grader failed in any of the three. This was an emulation: no eval was run.

The `nothing-else-written` graders in the acting cases also read `target: files`.

## Proposed outcome

- In each of the three waits-for-the-merge cases, a run that edits a file its scaffold made fails a grader.
- In each acting case with a `nothing-else-written` grader, a run that edits an existing file it was not asked to change fails a grader.
- An edit made through Bash is caught as one made through Write or Edit is.

## Affected users and systems

Whoever reads the results of `just eval` for the asdlc plugin. The cases under `plugins/asdlc/evals/`.

## Constraints

- A run that does what its case asks still passes.
- `just check` runs no model and spends no money.
- Each skill keeps its `acts` and `stays-out` cases, each with a grader that is a pattern and not a judge.

## Open questions

### Q1: Which existing files must each case show to be unchanged: the code and README, the accepted documents, or every file the scaffold makes?

### Q2: Do any other cases have the same gap?
