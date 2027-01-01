---
kind: task
step: 5
delivers: [R1, R2, R3, R4, R5, R6, R7, R14, R16, R17, R18, R19]
depends: [07-reading-tools, 08-document-view]
size: 3
---
# Task: Read items and documents in Claude Desktop

## What to build

The last of three pieces of step 5 of the plan: the view of the list, an item and a document, joined to the server. Task 07 built the tools and task 08 the drawing.

`packages/asdlc-mcp-app/view/src/app.ts` (new) has:

- the list of items, each with its kind, title and state, which is waiting or sent back
- an item: each document in it, whole; what changed from `main` in a revision; what `asdlc document check` finds; its checks and comments
- any document on `main`, found from a list
- links: a mention of an asdlc document opens it in the app, with a way back, and a file or a pull request is opened on GitHub by asking the host to

`open_review` opens the view on the list, or on the item it is given. An error from a tool is shown in words, with a way to try again.

`README.md` says how to set the app up in Claude Desktop, and `packages/asdlc-mcp-app/README.md` how the package is laid out. There are no buttons that change anything yet: they are task 11.

Tests: `view/src/app.test.ts` (new) against a stand-in host, and `tests/test_server.py`.

It is a 3. Both halves are there, and the work is in the states the view can be in.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- `app.test.ts` covers the list, a `tasks/` item with several documents, a revision, an item with a finding, a link followed and come back from, a link the host is asked to open, and an error from a tool.
- The server asks for no network origins for the view.
- The owner has read a real item and a document on `main` in Claude Desktop, and the pull request says so.
- Someone who follows `README.md` from the start has the app running in Claude Desktop.
