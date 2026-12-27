---
kind: task
step: 2
delivers: [R2, R5]
depends: [01-pin-waits-cases]
size: 2
---
# Task: The acting cases pin every file their scaffold makes

## What to build

Step 2 of `intent/graders-catch-edited-files/plan.md`. It uses the form of grader and the test in `tests/test_evals.py` that the task `01-pin-waits-cases` adds.

Add the same graders to the `case.yaml` of the six acting cases under `plugins/asdlc/evals/` that have a `nothing-else-written` grader: one for each file the case's `scaffold.sh` leaves outside `.git/`. Keep `nothing-else-written` and every other grader, and add the six names to the tuple of the test.

- `intent-in-their-words`: `README.md`.
- `spec-from-an-accepted-intent`: `README.md`, `claims_gateway.py`, `intent/claim-steps/intent.md`, `portal/adjuster_view.py`.
- `plan-from-an-accepted-spec`: those four, `intent/claim-steps/spec.md` and `tests/test_adjuster_view.py`.
- `tasks-from-an-accepted-plan` and `tasks-with-a-spike`: those six and `intent/claim-steps/plan.md`.
- `tasks-with-a-handed-over-step`: those seven and `intent/lead-access/intent.md`.

Cases built on a similar scaffold do not all hold the same file contents, so take each pattern from that case's own built scaffold. Run no eval.

## Done when

- Each of the six cases has a grader of that form for every file its scaffold leaves outside `.git/`, and every grader it had before is still there.
- The test in `tests/test_evals.py` runs for all nine cases, the three waits-for-the-merge cases and these six.
- With one line of one of the six scaffolds changed and its grader left alone, `uv run pytest tests/test_evals.py` fails naming that case and file; the change is then undone.
- `just check` passes.
