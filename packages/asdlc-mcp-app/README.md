# asdlc-mcp-app

An MCP server that shows asdlc documents for review in Claude Desktop. It is a Python package of its own: it has its own dependencies, lockfile, environment and tests, and imports nothing from `asdlc`.

[Review in Claude Desktop](../../README.md#review-in-claude-desktop) in the root README says how to set it up. It reads, and has no button yet that accepts a document, comments on one or sends one back.

## The server

`asdlc-mcp-app --repository <checkout>` serves over stdio. It learns everything by running `asdlc`, and `src/asdlc_mcp_app/command.py` is the only module that starts a program.

| Flag | What it says |
|---|---|
| `--repository` | the full path of a checkout of the repository to review |
| `--asdlc`, `--git`, `--gh` | the full path of each program, for when it is not on `PATH`. An app started from the macOS Dock does not get the shell's `PATH` |

Claude sees three tools, which only read: `open_review`, `list_items` and `read_document`. The view has four more, which Claude does not see: `view_items`, `view_item`, `view_documents` and `view_document`. Each gives what `asdlc` printed with `--json`, unchanged. In a client that shows no views, `open_review` answers with the list as text.

Three more tools act, and only for the view: `accept_item`, `comment_on_item` and `send_item_back`. Each runs one `asdlc branch set`, and refuses in a client that shows no views. `accept_item` merges only the commit the owner was shown, and answers `moved` when the branch has a newer one. The view has no buttons for them yet.

## Run its checks

`just check-app`, from anywhere in the repository. It needs Node 22.22.2 or a later LTS release.

`.python-version` asks for Python 3.14. On the 3.15 beta, `cryptography`, which `mcp` needs, does not import.

## The view

`view/` is TypeScript, and `npm run build` there writes `src/asdlc_mcp_app/view.html`: one file, with its script and styles inside it. That file is committed, so the package needs no Node. Build it again after any change under `view/`.

- `src/app.ts` is the places the owner can be (the list of what waits, one item, the documents on `main`, one of those), what is read for each and the way back. Each place is filled by one of the view's tools. It asks the host to open a page on GitHub, and loads nothing itself.
- `src/main.ts` connects it to the host, and `src/make.ts` makes elements, with text put in as text.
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
