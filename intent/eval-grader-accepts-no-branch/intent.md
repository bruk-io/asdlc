---
kind: intent
author: asdlc-loop
---
# Intent: tasks-with-an-open-question fails a correct run that leaves no branch without using git branch -d

## Problem

The eval case `tasks-with-an-open-question` says no branch is left behind. Its grader `no-branch-left-behind` instead requires a Bash call of `git branch -d tasks/claim-steps`. A run that never makes the branch, or removes it another way such as with `--delete`, fails although no branch is left.

`plugins/asdlc/skills/generating-tasks/SKILL.md` says to make the branch first and then run `git branch -d`, so a run that follows the skill passes. The false failure mainly hits runs that skip the branch, including the runs without the plugin. This was read from the case and the skill; no eval was run.

## Proposed outcome

- A run that ends with no `tasks/claim-steps` branch passes `no-branch-left-behind`, however it got there.
- A run that leaves the `tasks/claim-steps` branch behind fails it.

## Affected users and systems

People who run `just eval` and read its results. `plugins/asdlc/evals/tasks-with-an-open-question/case.yaml`.

## Constraints

- The case keeps a grader that is a pattern and not a judge.
- The case still fails a run that cuts a task or pushes.

## Open questions
