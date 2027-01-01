---
kind: task
step: 6
delivers: [R8, R9, R10, R11, R12, R13, R14]
depends: [09-review-view, 10-acting-tools]
size: 3
---
# Task: Accept, comment on and send back an item in the app

## What to build

The second of two pieces of step 6 of the plan: the buttons. Task 10 built the tools they call. This ends the first milestone.

In `packages/asdlc-mcp-app/view/src/app.ts`, an item has:

- an accept and merge button, which sends the commit on show. It is off while a request is under way, so a second press merges nothing twice. When the item cannot be merged, the reason is there in place of the button.
- a comment box, and a way to send the item back with a reason. A reason is required.
- an answer to each: the item leaves the list once it is merged, and a comment or a sent-back state shows. What was typed is kept when the request fails.

When the branch has moved, nothing is merged, and the view loads the new text and says so. Nothing in a document can press a button.

Tests: `view/src/app.test.ts`.

The task ends with the owner accepting a real item in Claude Desktop. The owner presses the button, never an agent.

It is a 3. The tools are there, and the work is in the states around a press.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- `app.test.ts` covers a merge, a press while a request is under way, an item that cannot be merged, a branch that moved, a request that failed with the text kept, and sending back with no reason.
- The owner has accepted one real item in Claude Desktop, and the pull request links it.
- Asked in the same conversation to accept an item, Claude had no tool to do it with.
