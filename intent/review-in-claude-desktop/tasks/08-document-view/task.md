---
kind: task
step: 5
delivers: [R1, R2, R3, R4, R5, R6, R7, R14, R16, R17, R18, R19]
depends: [02-document-marks]
size: 3
---
# Task: Draw a document with its marks and links

## What to build

The second of three pieces of step 5 of the plan: the view's build, and the part of it that draws one document. Task 07 is the server, and the two can be built at the same time. Task 09 joins them.

- `packages/asdlc-mcp-app/view/` (new) is TypeScript with a `package.json` and `package-lock.json` of its own. It builds with `@modelcontextprotocol/ext-apps` into one file, `packages/asdlc-mcp-app/src/asdlc_mcp_app/view.html`, which replaces the one written by hand in task 01, is committed, and has its script and styles inside it.
- `view/src/render.ts` turns a document's text and its spans, in the shape `asdlc document show --json` prints, into nodes. It sets text with `textContent` only. Markdown such as headings, lists, tables and code fences is laid out, and HTML in a document is shown as it is written. It holds no rule about what a mark or a link is.
- Each kind of mark has a class and a look of its own, in light and in dark, and does not rest on colour alone.
- The view asks for no network origins.

Add a `check-app` recipe to the `justfile` and a job to `.github/workflows/ci.yml`. Both run ruff, mypy and pytest in the package and the view's tests, and fail when a fresh build differs from `view.html`. Add the one line for `just check-app` to `CLAUDE.md`. Until task 09, the view shows a document given to it in a test.

Tests: `view/src/render.test.ts` (new).

Changing `CLAUDE.md` calls for `uv run asdlc eval start`, which spends money. Ask the person first, and say in the pull request when it was not run.

It is a 3. The marks are worked out already. The work is in the drawing and in a build that gives the same file each time.

## Done when

- `just check-app` and `just check` pass, and their output is in the pull request.
- CI runs `check-app`, and it fails when `view.html` is changed by hand.
- `render.test.ts` has a case for each kind of mark having its own class.
- A document holding a script, an image, an event handler and a button shows them as text, and nothing runs or loads.
- A span that starts or ends after a character outside the basic plane, such as an emoji, marks the right text.
- A screenshot of a real spec, in light and in dark, is in the pull request.
