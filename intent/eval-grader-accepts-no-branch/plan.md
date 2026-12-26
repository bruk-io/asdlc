---
kind: plan
---
# Plan: tasks-with-an-open-question fails a correct run that leaves no branch without using git branch -d

## Files that change

- plugins/asdlc/evals/tasks-with-an-open-question/case.yaml
- tests/test_evals.py

## Order of work

### Step 1: Judge the branch that is left, and hold the pattern to what git writes
- delivers: R1, R2

In `plugins/asdlc/evals/tasks-with-an-open-question/case.yaml`, replace the grader `no-branch-left-behind`, now a `tool_used` grader on `git branch -d tasks/claim-steps`, with this one under the same name:

```yaml
  - name: no-branch-left-behind
    type: regex
    target: files
    pattern: ^\.git/(logs/)?refs/heads/tasks/claim-steps$
    flags: m
    match: not_contains
```

No other grader in the case changes, and neither do `scaffold.sh` beside it, the `generating-tasks` skill or `src/asdlc`.

In `tests/test_evals.py`, add a test that runs no model:

1. Build the case's repository with the helper that is there, `built("tasks-with-an-open-question", tmp_path)`.
2. Read `plugins/asdlc/evals/tasks-with-an-open-question/case.yaml` with `yaml.safe_load`, take the `pattern` of the grader named `no-branch-left-behind`, and search with it under `re.MULTILINE`.
3. Take the set of files under the repository, `.git/` included, as paths from its root joined one to a line.
4. Run `git(root, "switch", "-c", "tasks/claim-steps")`. Check that the pattern matches among the files that are new since step 3.
5. Run `git(root, "switch", "main")`, then `git(root, "branch", "--delete", "tasks/claim-steps")`. Check that the pattern matches none of the files that are new since step 3.

The test fails on the grader as it is now, which has no `pattern`. Run it with `uv run pytest tests/test_evals.py`, then run `just check`.

## Risks

- The pattern rests on git keeping a branch as a file, `.git/refs/heads/tasks/claim-steps`, with its reflog under `.git/logs/`. A repository that uses git's reftable format has neither, and there a left-behind branch would pass this grader. The new test fails on such a git, because it expects a match once the branch is made.
- C1: no eval run has judged the new grader. The test checks the pattern against git, not against what the eval harness lists for `target: files`. The spec records the decision to accept the grader without a run now, made by an agent in the owner's place: the next `just eval` reads this grader's result for this case against what the run did. This plan runs no eval.

## Proof

- R1: the new test in `tests/test_evals.py`, where the pattern matches none of the new files once the branch is deleted with `git branch --delete`. A run that never makes the branch adds no such file either.
- R2: the same test, where the pattern matches among the files git adds when `tasks/claim-steps` is made.
- `just check` exits 0.
