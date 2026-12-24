---
kind: task
step: 6
delivers: [R13, R14]
depends: [05-guard-fails-closed]
size: 3
---
# Task: The install matcher and the release

## What to build

Step 6 of the plan: the `SessionStart` matcher, whatever task 01 found is needed to keep `PATH` after `/clear`, and the version bump.

It is a 3: small, and it is what puts the new hooks on an installed plugin.

## Done when

- `just check` passes, and its output is in the pull request.
- The install is matched on `startup|resume|fork` only.
- The version in `plugin.json`, `pyproject.toml`, `uv.lock` and the test is the next one.
