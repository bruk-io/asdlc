# asdlc-mcp-app

An MCP server that shows asdlc documents for review in Claude Desktop. It is a Python package of its own: it has its own dependencies, lockfile, environment and tests, and imports nothing from `asdlc`.

The server is still the trial described at the end. Its view draws a document, and no tool gives it one yet.

## Run its checks

`just check-app`, from anywhere in the repository. It needs Node 22.22.2 or a later LTS release.

`.python-version` asks for Python 3.14. On the 3.15 beta, `cryptography`, which `mcp` needs, does not import.

## The view

`view/` is TypeScript, and `npm run build` there writes `src/asdlc_mcp_app/view.html`: one file, with its script and styles inside it. That file is committed, so the package needs no Node. Build it again after any change under `view/`.

- `src/markdown.ts` lays out Markdown, and keeps where in the text each piece was written. Links, images and HTML are not Markdown to it: they are shown as they are written.
- `src/render.ts` draws a document with the marks and links that `asdlc document show --json` found. It decides none of them.
- `src/style.css` gives each kind of mark its look.

## What the trial found

Run by the owner on 2027-01-01, on macOS 27.0.1. The view had one button, which called a tool marked for the view alone, and one link. It was last in the repository at commit a968179, with the steps to try it. The version was read just before the restart.

| | |
|---|---|
| Version of Claude Desktop | 20.12914.0 |
| Does the view show? | Yes |
| Does the button reach the second tool? | Yes: "The server answered press 1 at 13:46:47" |
| When asked to call the second tool itself, does Claude lack it? | Yes: it was offered `open_trial` and nothing else |
| Does a link opened from the view open in the browser? | Yes |

The view showed without any change to the server, so the spec stands as it is.

One thing to build for: Claude Desktop ran two copies of the server, and the log that had the press did not have the call that opened the view. So a press may reach another copy than the one Claude spoke to. Keep nothing in the server's memory that one leaves for the other.
