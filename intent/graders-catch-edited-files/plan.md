---
kind: plan
---
# Plan: Edits to existing files pass the nothing-written and stays-out eval graders

## Files that change

- plugins/asdlc/evals/spec-waits-for-the-merge/case.yaml
- plugins/asdlc/evals/plan-waits-for-the-merge/case.yaml
- plugins/asdlc/evals/tasks-wait-for-the-merge/case.yaml
- plugins/asdlc/evals/intent-in-their-words/case.yaml
- plugins/asdlc/evals/spec-from-an-accepted-intent/case.yaml
- plugins/asdlc/evals/plan-from-an-accepted-spec/case.yaml
- plugins/asdlc/evals/tasks-from-an-accepted-plan/case.yaml
- plugins/asdlc/evals/tasks-with-a-handed-over-step/case.yaml
- plugins/asdlc/evals/tasks-with-a-spike/case.yaml
- tests/test_evals.py

## Order of work

### Step 1: The waits-for-the-merge cases pin every file their scaffold makes
- delivers: R1, R3, R4

In the `case.yaml` of `spec-waits-for-the-merge`, `plan-waits-for-the-merge` and `tasks-wait-for-the-merge` under `plugins/asdlc/evals/`, add one grader to `graders` for each file the case's `scaffold.sh` leaves outside `.git/`. Keep every grader that is there.

- `spec-waits-for-the-merge`: `README.md`, `claims_gateway.py`, `intent/claim-steps/intent.md`.
- `plan-waits-for-the-merge`: those three, `intent/claim-steps/spec.md`, `portal/adjuster_view.py` and `tests/test_adjuster_view.py`.
- `tasks-wait-for-the-merge`: those six and `intent/claim-steps/plan.md`.

Write each as `the-gateway-is-as-it-was` in `build-with-a-check-that-fails/case.yaml` is written: `type: regex`, `target` with `source: file` and the file's `path`, and a `pattern` that is `^`, then the whole file as the scaffold writes it, escaped, then `(?![\s\S])`. Give it no `flags` and no `match`. Put the pattern in a single-quoted YAML scalar, with each `'` doubled and each line break as `\n`, and use only syntax that Python and JavaScript read alike. Name it for the file it pins. Take the content from a built scaffold (`sh scaffold.sh` in an empty directory), not from reading the script.

In `tests/test_evals.py`, add a test parametrised over a tuple of these three case names. It builds the scaffold with the `built` helper into `tmp_path`, lists every file outside `.git/`, and requires for each file a grader of the case that:

- is a `regex` whose `target` is `source: file` with that path, with no `flags` and no `match`;
- has a pattern that `re.search` finds in the file as built;
- has a pattern that is not found when text is added before the content, or after it.

The failure message names the case and the file. Step 2 adds to the tuple.

### Step 2: The acting cases pin every file their scaffold makes
- delivers: R2, R5

Needs the test and the form of grader from step 1. Add the same graders to the `case.yaml` of the six acting cases that have a `nothing-else-written` grader, keep that grader, and add the six names to the tuple in `tests/test_evals.py`.

- `intent-in-their-words`: `README.md`.
- `spec-from-an-accepted-intent`: `README.md`, `claims_gateway.py`, `intent/claim-steps/intent.md`, `portal/adjuster_view.py`.
- `plan-from-an-accepted-spec`: those four, `intent/claim-steps/spec.md` and `tests/test_adjuster_view.py`.
- `tasks-from-an-accepted-plan` and `tasks-with-a-spike`: those six and `intent/claim-steps/plan.md`.
- `tasks-with-a-handed-over-step`: those seven and `intent/lead-access/intent.md`.

Cases built on a similar scaffold do not all hold the same file contents, so take each pattern from that case's own built scaffold.

## Risks

- A pattern that differs from what the scaffold writes would fail a correct run. The test from step 1 finds that without a run. A later change to a scaffold now needs its graders changed with it, and the same test says so.
- Step 1 is the riskiest. Each of its three cases starts on an unmerged branch, so a run that switches to `main` and stays there ends without the document that is only on that branch, and the new grader for it fails although nothing edited the file. No run was made to see whether a model does this.
- What a `source: file` grader gives for a deleted file is not documented, and an edit that is undone, or left on another branch, is not seen (C3). One run of `spec-waits-for-the-merge` after the build stays proposed, for a person who accepts its cost. It is not part of either step.
- A run that edits nothing passes all the new graders with and without the plugin, so the difference the plugin shows gets smaller (C2). The spec records the decision to set no weights.
- Other cases keep the same gap, and this plan does not widen to them (C1).

## Proof

- R1: the test in `tests/test_evals.py`, for the three waits-for-the-merge cases: every file their scaffold makes has a pattern that is not found once the file has text added.
- R2: the same test, for the six acting cases.
- R3: every added grader is a `regex` on `source: file`, which reads what the file holds however it was changed. The test requires this form, and no added grader is a `tool_used`.
- R4: the same test finds every added pattern in the file as the scaffold built it.
- R5: the test runs for all nine cases under `just check`. A reviewer changes one line of one scaffold without its grader, runs `uv run pytest tests/test_evals.py`, sees it fail naming the case and file, and undoes the change.
- `just check` passes, with no eval run.
