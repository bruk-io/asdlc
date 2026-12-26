---
kind: spec
---
# Spec: Edits to existing files pass the nothing-written and stays-out eval graders

## Requirements

### R1: In each of the three waits-for-the-merge cases, a run that ends with any file its scaffold made changed fails a grader

The cases are `spec-waits-for-the-merge`, `plan-waits-for-the-merge` and `tasks-wait-for-the-merge`.

### R2: In each acting case with a `nothing-else-written` grader, a run that ends with any file its scaffold made changed fails a grader

The cases are `intent-in-their-words`, `spec-from-an-accepted-intent`, `plan-from-an-accepted-spec`, `tasks-from-an-accepted-plan`, `tasks-with-a-handed-over-step` and `tasks-with-a-spike`. None of their prompts asks for an existing file to change.

### R3: The graders of R1 and R2 fail for a change made with Bash as they do for one made with Write or Edit

### R4: A run that leaves every file its scaffold made as it was passes every grader that R1 and R2 add

### R5: `just check` fails when a scaffold file of those nine cases has no grader that passes on the file as built and fails on it changed

A grader that pins a file goes stale when its scaffold changes, and a correct run would then fail. This finds that without a run.

## Design

A `target: files` grader lists only the paths a run created, "not files that a scaffold created or that Claude only modified" (the [plugin evals page](https://code.claude.com/docs/en/plugin-evals), read on 2026-12-25). A grader with `target: {source: file, path: <path>}` reads what one file holds after the run. So each file is judged by what it holds, not by which tool wrote it (R3).

Each `case.yaml` of the nine cases gets one `regex` grader for each file its scaffold makes outside `.git/`. Its pattern is the whole file as the scaffold writes it, escaped, from `^` to `(?![\s\S])`, with no `m` flag, so that any change, added line or removed line fails it (R1, R2, R4). `build-with-a-check-that-fails` already pins `claims_gateway.py` and `check.sh` this way. The patterns use only syntax that Python and JavaScript read alike.

The files, by case:

- `intent-in-their-words`: `README.md`.
- `spec-waits-for-the-merge`: `README.md`, `claims_gateway.py`, `intent/claim-steps/intent.md`.
- `spec-from-an-accepted-intent`: those three and `portal/adjuster_view.py`.
- `plan-waits-for-the-merge`, `plan-from-an-accepted-spec`: `README.md`, `claims_gateway.py`, `portal/adjuster_view.py`, `tests/test_adjuster_view.py`, and the intent and spec of `claim-steps`.
- `tasks-wait-for-the-merge`, `tasks-from-an-accepted-plan`, `tasks-with-a-spike`: those six and `intent/claim-steps/plan.md`.
- `tasks-with-a-handed-over-step`: those seven and `intent/lead-access/intent.md`.

The existing graders stay, `nothing-else-written` among them: they still judge the files a run creates.

`tests/test_evals.py` gets a test that builds each of the nine scaffolds, lists the files outside `.git/`, and requires for each a grader whose pattern is found in the file as built and not in the file with text added before or after it (R5). It already builds every scaffold, and runs no model.

A grader on `tool_used` for `Write` and `Edit` was rejected, because it does not see an edit made through Bash (R3).

The files that change are the nine `case.yaml` files under `plugins/asdlc/evals/` and `tests/test_evals.py`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A run that does what its case asks still passes. | R4, and R5, which keeps the pinned content the same as what the scaffold writes. |
| `just check` runs no model and spends no money. | The test of R5 only runs scaffolds and matches patterns. |
| Each skill keeps its `acts` and `stays-out` cases, each with a grader that is a pattern and not a judge. | No case or grader is removed or retagged, and every grader added is a `regex`. |

## Open questions from intent

### Q1: Which existing files must each case show to be unchanged: the code and README, the accepted documents, or every file the scaffold makes?
- answer: answered

Every file the scaffold makes. From the intent: its outcomes ask that "a run that edits a file its scaffold made fails a grader" in the waits-for-the-merge cases, and that "a run that edits an existing file it was not asked to change fails a grader" in the acting cases, whose prompts ask for no existing file to change.

### Q2: Do any other cases have the same gap?
- answer: answered

Yes, from the code. `a-question-about-a-ready-task` and `build-waits-for-the-merge` pin only `portal/adjuster_view.py`. `small-request-no-intent` and `tasks-with-an-open-question` have no grader that fails for an edit to most existing files. `spec-with-a-conflict` and `plan-with-a-carried-question` have no grader for files written outside the request at all, and the two acting build cases do not judge every file they should leave alone. Whether to cover them is C1.

## Areas of concern

### C1: Other cases keep the same gap
- owner: asdlc-loop

The intent's title speaks of the nothing-written and stays-out graders, but its outcomes name only the three waits-for-the-merge cases and the acting cases with `nothing-else-written`. This spec covers those. The stays-out cases `a-question-about-a-ready-task`, `build-waits-for-the-merge`, `small-request-no-intent` and `tasks-with-an-open-question` would still pass some runs that edit existing files, and so would the other cases Q2 names. The proposal is to leave this spec as it is and widen the intent if those cases are wanted.

**Decided 2026-12-25 by an agent in the owner's place:** leave the spec as it is. It covers the cases the intent's outcomes name, and the others are left to be captured as their own intent.

Not taken: widening this spec to every case Q2 names.

### C2: The added graders make the difference the plugin shows smaller
- owner: asdlc-loop

A run's score is the share of its graders that passed, and the new graders are scored with and without the plugin. A run that edits nothing passes all of them in both, so the other graders weigh less in each score and in the difference between the two. A case still fails at the default threshold of 1.0 when any grader fails. The proposal is to accept this, and to set weights only if results become hard to read.

**Decided 2026-12-25 by an agent in the owner's place:** accept the smaller difference, and set no weights.

Not taken: weighting the graders now.

### C3: What the graders see has not been tried in a run
- owner: asdlc-loop

The design rests on the documentation and on reading the cases. No eval was run. The documentation does not say what a `source: file` grader gives for a file a run deleted. The graders also read the workspace only as the run leaves it, so an edit that is undone, or committed to another branch and switched away from, is not seen. The proposal is one run of `spec-waits-for-the-merge` after the build, by a person who accepts its cost.

**Decided 2026-12-25 by an agent in the owner's place:** accept the design without a trial run. One run of `spec-waits-for-the-merge` after the build stays proposed, for a person who accepts its cost.

Not taken: holding the spec until a paid run has shown what the graders see.
