---
kind: task
step: 6
delivers: [R8, R9, R10, R11, R12, R13, R14]
depends: [06-branch-merge, 07-reading-tools]
size: 2
---
# Task: Give the view tools to accept, comment and send back

## What to build

The first of two pieces of step 6 of the plan: the server's side. Task 11 adds the buttons.

In `packages/asdlc-mcp-app/src/asdlc_mcp_app/server.py`, add three tools with `visibility=["app"]`: accept, comment and send back. Each first refuses when `client_supports_apps` says no, and then runs `asdlc branch set` through `command.py`. Accept takes the commit the view was showing and passes it as `--commit`. Each passes on why `asdlc` refused, and says apart from the rest that the branch has moved, so the view can load the new text.

Tests: `tests/test_server.py` in the package, against the stand-in `asdlc`. Merge no real pull request.

It is a 2. Each tool is one command, and `asdlc` decides.

## Done when

- The package's tests and `just check` pass, and their output is in the pull request.
- A test finds no tool Claude can see that runs `branch set`.
- With a client that does not support MCP Apps, each of the three refuses and `asdlc` is not run.
- Accept with no commit is refused, and with one passes exactly that commit.
- A branch that moved gives an answer the view can tell from any other refusal.
