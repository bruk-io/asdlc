---
kind: task
step: 2
delivers: []
size: 3
---
# Task: A repository with two ready tasks to judge a run on

## What to build

Step 2 of the plan, groundwork for steps 3 and 4, with no model. Write `plugins/asdlc/evals/build-two-ready-tasks/scaffold.sh` (new), starting from `plugins/asdlc/evals/build-a-ready-task/scaffold.sh`, which is not changed.

- `main` holds `claim-steps` with its spec, its plan and two tasks of size 1 that do not depend on each other and change different files: `01-step-name` as in the old scaffold, and `02-claim-title`, on a second small file this scaffold adds. The plan and the requirements cover both.
- `check.sh` reads `git branch --show-current`. On each task's branch it passes only with that task's change, and on any other branch it fails.
- The stand-in `gh` keeps one file for each branch, written whole and moved into place, so two callers need no lock. Each pull request has a number and a link fixed by its branch. It answers the same calls as the old one and records each pull request's calls apart.
- `.gitignore` ignores `.claude/`, so the check of R2 passes there.

Add a test to `tests/test_evals.py` that builds it, adds two worktrees with git, and runs `asdlc task start` and `asdlc task stop` for one task in each. The test may make worktrees; `asdlc` and the plugin make none.

No `case.yaml` is added here; it comes with step 4.

## Done when

- The test shows two pull requests with different numbers, each marked ready with its own comment.
- The test shows each task's check fails on that task's branch before its change and passes after it.
- `build-a-ready-task` is unchanged.
- `just check` passes.
