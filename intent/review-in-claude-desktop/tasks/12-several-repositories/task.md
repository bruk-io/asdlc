---
kind: task
step: 7
delivers: [R20]
depends: [09-review-view]
size: 3
---
# Task: Review several repositories in one app

## What to build

Step 7 of the plan, whole. Every tool has named its repository since task 07, so no tool changes what it takes.

- The app's configuration takes more than one checkout. Two that are the same repository are refused when the app starts, with a message that names them.
- `list_items` covers them all, in `packages/asdlc-mcp-app/src/asdlc_mcp_app/server.py`. Each item and each document says which repository it is from, in the text and in the view.
- In `view/src/app.ts`, the owner can show one repository or all of them.
- A repository that cannot be read is named with the reason, and the others are still shown.
- A link inside a document goes to the document's own repository.

`README.md` says how to add one. Tests: `tests/test_server.py` in the package and `view/src/app.test.ts`.

It is a 3. The calls are ready for it. The work is in a list where one part can fail.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- With two repositories, each item and document says which one it is from, in text and in the view.
- With one of the two unreadable, the other's items are shown and the first is named with the reason.
- A configuration with one repository works as it did before.
