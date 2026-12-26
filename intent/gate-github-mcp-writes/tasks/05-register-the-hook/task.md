---
kind: task
step: 5
delivers: [R1, R4]
depends: [03-write-hook, 04-refuse-when-the-hook-cannot-judge]
size: 2
---
# Task: Register the write hook and say what is refused

## What to build

Step 5 of the plan: register the hook, last, so that no call reaches it before the command (`03-write-hook`) and the fallback in `run-gate` (`04-refuse-when-the-hook-cannot-judge`) both know it.

In `plugins/asdlc/hooks/hooks.json`, add a `PreToolUse` entry matched on `mcp__.*__(push_files|create_or_update_file|delete_file)` that runs `"${CLAUDE_PLUGIN_ROOT}/scripts/run-gate" write`, with `"timeout": 60` and `"onFailure": "block"`, and name these calls in the file's `description`.

In `README.md`, add `write` to the hook names in the row for `asdlc hook run`. Under "Who may merge", add these three calls to `main`, or with no branch, to what is refused, both with a grant missing and when the hook cannot run. Say that `update_pull_request_branch` is not refused.

In `CLAUDE.md`, name `asdlc hook run write` and when it runs, in the `plugins/asdlc/` entry of the Layout section.

## Done when

- `tests/test_gate.py`: the matcher in `hooks.json` matches the three tools and not a tool that reads.
- `tests/test_gate.py`: the installed command and `run-gate write` together refuse a write to `main` and let another branch through.
- `README.md` lists `write` for `asdlc hook run`, the refused calls, and that `update_pull_request_branch` is not refused.
- `CLAUDE.md` names `asdlc hook run write` and when it runs.
- `just check` passes.
