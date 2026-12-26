---
kind: task
step: 1
delivers: [R1, R2]
size: 2
---
# Task: Judge the branch that is left, and hold the pattern to what git writes

## What to build

This is step 1 of `intent/eval-grader-accepts-no-branch/plan.md`.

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
2. Read the case's `case.yaml` with `yaml.safe_load`, take the `pattern` of the grader named `no-branch-left-behind`, and search with it under `re.MULTILINE`.
3. Take the set of files under the repository, `.git/` included, as paths from its root joined one to a line.
4. Run `git(root, "switch", "-c", "tasks/claim-steps")`. Check that the pattern matches among the files that are new since item 3.
5. Run `git(root, "switch", "main")`, then `git(root, "branch", "--delete", "tasks/claim-steps")`. Check that the pattern matches none of the files that are new since item 3.

The test fails on the grader as it is now, which has no `pattern`. Run it with `uv run pytest tests/test_evals.py`, then run `just check`.

The pattern rests on git keeping a branch as a file, with its reflog under `.git/logs/`. A repository that uses git's reftable format has neither, and the new test fails on such a git. No eval run has judged the new grader (C1 in the spec): the next `just eval` reads its result for this case against what the run did. This task runs no eval.

## Done when

- `no-branch-left-behind` in the case is the `regex` grader above, and no other grader in the case changes.
- A test in `tests/test_evals.py` reads the pattern from `case.yaml`, and checks that it matches among the files git adds when `tasks/claim-steps` is made.
- The same test checks that the pattern matches none of the files new since the scaffold once the branch is deleted with `git branch --delete`.
- The task changes nothing in `scaffold.sh`, the `generating-tasks` skill or `src/asdlc`.
- `just check` exits 0.
