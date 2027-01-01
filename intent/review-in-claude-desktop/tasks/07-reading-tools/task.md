---
kind: task
step: 5
delivers: [R1, R2, R3, R4, R5, R6, R7, R14, R16, R17, R18, R19]
depends: [04-branch-show]
size: 3
---
# Task: Serve items and documents as text from the app

## What to build

The first of three pieces of step 5 of the plan: the app's server. Task 08 draws a document, and task 09 joins the two. Task 01 made the package, and tasks 02, 03 and 04 the commands it runs.

- `packages/asdlc-mcp-app/src/asdlc_mcp_app/command.py` (new) runs `asdlc` with `--json` and `--root`, and is the only module that starts a program. Where `asdlc`, `git` and `gh` are is set in the app's configuration, because an app started from the macOS Dock does not get the shell's `PATH`. When one is missing, the answer names it and the setting.
- `packages/asdlc-mcp-app/src/asdlc_mcp_app/server.py` loses the trial's tools and gets its real ones. Claude can see `open_review`, `list_items` and `read_document`. Each answers in text, with one list or one document at a time. Tools marked `visibility=["app"]` give the view the list, an item and a document as data.
- Each call names its repository, though only one is configured for now, so that task 12 changes no tool.
- When `client_supports_apps` says no, `open_review` answers with the list as text.

Tests: `tests/test_command.py` (new) and `tests/test_server.py` in the package, against a stand-in `asdlc` that prints output the real `asdlc` printed. Say in the test file how that output was made.

It is a 3. The server's frame is there from task 01, and the commands decide everything.

## Done when

- The package's own tests pass, or `just check-app` when task 08 is on `main`, and so does `just check`. The output is in the pull request.
- A test finds no module but `command.py` that starts a program, and none that opens a connection.
- No tool Claude can see changes anything.
- With a client that does not support MCP Apps, `open_review` answers with the list as text.
- When `asdlc` fails or is missing, each tool says so in words, and never gives an empty list.
- Nothing in the package imports `asdlc`.
