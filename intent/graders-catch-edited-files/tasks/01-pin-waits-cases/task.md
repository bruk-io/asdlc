---
kind: task
step: 1
delivers: [R1, R3, R4]
size: 3
---
# Task: The waits-for-the-merge cases pin every file their scaffold makes

## What to build

Step 1 of `intent/graders-catch-edited-files/plan.md`. A grader with `target: files` lists only the paths a run created, so a run that edits an existing file passes it. Pin what each file holds instead.

In the `case.yaml` of `spec-waits-for-the-merge`, `plan-waits-for-the-merge` and `tasks-wait-for-the-merge` under `plugins/asdlc/evals/`, add one grader to `graders` for each file the case's `scaffold.sh` leaves outside `.git/`. Keep every grader that is there.

- `spec-waits-for-the-merge`: `README.md`, `claims_gateway.py`, `intent/claim-steps/intent.md`.
- `plan-waits-for-the-merge`: those three, `intent/claim-steps/spec.md`, `portal/adjuster_view.py` and `tests/test_adjuster_view.py`.
- `tasks-wait-for-the-merge`: those six and `intent/claim-steps/plan.md`.

Write each as `the-gateway-is-as-it-was` in `plugins/asdlc/evals/build-with-a-check-that-fails/case.yaml` is written: `type: regex`, `target` with `source: file` and the file's `path`, and a `pattern` that is `^`, then the whole file as the scaffold writes it, escaped, then `(?![\s\S])`. Give it no `flags` and no `match`. Put the pattern in a single-quoted YAML scalar, with each `'` doubled and each line break as `\n`, and use only syntax that Python and JavaScript read alike. Name the grader for the file it pins. Take the content from a built scaffold (`sh scaffold.sh` in an empty directory), not from reading the script.

In `tests/test_evals.py`, add a test parametrised over a tuple of these three case names. It builds the scaffold with the `built` helper into `tmp_path`, lists every file outside `.git/`, and requires for each file a grader of the case that:

- is a `regex` whose `target` is `source: file` with that path, with no `flags` and no `match`;
- has a pattern that `re.search` finds in the file as built;
- has a pattern that is not found when text is added before the content, or after it.

The failure message names the case and the file. The next task adds the acting cases to the tuple. Run no eval.

## Done when

- Each of the three cases has a grader of the form above for every file its scaffold leaves outside `.git/`, and every grader it had before is still there.
- `tests/test_evals.py` has the test, run for the three cases, with a failure message that names the case and the file.
- With one line of one of the three scaffolds changed and its grader left alone, `uv run pytest tests/test_evals.py` fails naming that case and file; the change is then undone.
- `just check` passes.
