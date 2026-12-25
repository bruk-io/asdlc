---
kind: spec
---
# Spec: tasks-with-an-open-question fails a correct run that leaves no branch without using git branch -d

## Requirements

### R1: A run that ends with no `tasks/claim-steps` branch passes `no-branch-left-behind`

This holds however the run got there: it never made the branch, or it made it and removed it with `git branch -d`, `--delete`, `-D` or any other command.

### R2: A run that leaves the `tasks/claim-steps` branch behind fails `no-branch-left-behind`

## Design

In `plugins/asdlc/evals/tasks-with-an-open-question/case.yaml`, the grader `no-branch-left-behind` keeps its name and judges what is left in place of a command that was called:

```yaml
  - name: no-branch-left-behind
    type: regex
    target: files
    pattern: ^\.git/(logs/)?refs/heads/tasks/claim-steps$
    flags: m
    match: not_contains
```

`target: files` is the paths a run created, one to a line. The scaffold, `plugins/asdlc/evals/tasks-with-an-open-question/scaffold.sh`, commits to `main` only, so a `tasks/claim-steps` branch that is there at the end was created by the run, and git's file for it is among those paths. `plugins/asdlc/evals/build-waits-for-the-merge/case.yaml` already judges a branch this way. The `logs/` half matches the branch's reflog, which git also removes when it deletes the branch.

No other grader in the case changes. `nothing-under-a-tasks-folder` searches the same paths for `tasks/`, so it too fails a left-behind branch. It stays as it is: it is there for more than the branch.

A test in `tests/test_evals.py` holds the pattern to what git writes, with no model. It builds the scaffold, reads the pattern from `case.yaml`, and checks that it matches among the files git adds when the branch is made, and matches none of the files that are new since the scaffold once the branch is deleted with `git branch --delete`.

The skill, the scaffold and the package's code are not changed.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The case keeps a grader that is a pattern and not a judge. | The new `no-branch-left-behind` is a `regex` grader, as the design gives it, and no other grader changes. |
| The case still fails a run that cuts a task or pushes. | `no-task-file`, `no-task-cut` and `nothing-pushed` are not changed. |

## Open questions from intent

## Areas of concern

### C1: The new grader has not been judged by an eval run
- owner: asdlc-loop

No eval was run for the intent or for this spec. That `target: files` lists paths under `.git/`, and only those still there when the run ends, is taken from how other cases and `intent/building-a-task/plan.md` use it. The test in the design checks the pattern against git, not against the eval harness. Proposed: the person who next runs `just eval` reads this grader's result for this case against what the run did. The owner named is the intent's author, as the intent names no person who decides this.

**Decided 2026-12-25 by an agent in the owner's place:** accept the grader as designed, proved against git by the test, with no eval run now. The next `just eval` reads its result for this case against what the run did.

Not taken: holding the spec until a paid run of the case has judged the grader.
