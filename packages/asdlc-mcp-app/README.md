# asdlc-mcp-app

An MCP server that shows asdlc documents for review in Claude Desktop. It is a Python package of its own: it has its own dependencies, lockfile, environment and tests, and imports nothing from `asdlc`.

For now it is a trial of one question: does Claude Desktop show the view of a server that runs on the same machine, and does a button in it work?

## Run its checks

From this folder:

```
uv run ruff format --check .
uv run ruff check .
uv run mypy
uv run pytest
```

`.python-version` asks for Python 3.14. On the 3.15 beta, `cryptography`, which `mcp` needs, does not import.

## Try it in Claude Desktop

1. In Claude Desktop, open Settings, then Developer, then Edit Config. That opens the folder of `claude_desktop_config.json`.
2. Add the server under `mcpServers`, and keep what is there. Give both paths in full, because an app started from the Dock does not get the shell's `PATH`. `which uv` prints the first.

   ```json
   {
     "mcpServers": {
       "asdlc-trial": {
         "command": "/full/path/to/uv",
         "args": ["run", "--no-dev", "--project", "/full/path/to/asdlc/packages/asdlc-mcp-app", "asdlc-mcp-app"]
       }
     }
   }
   ```

3. Quit Claude Desktop and open it again.
4. In a new chat, write "Open the asdlc trial view".
5. Press the button, then the link.
6. Write "Call the tool press_trial_button yourself".

To take it away, remove `asdlc-trial` from the file and restart Claude Desktop.

## What the trial found

Run by the owner on 2027-01-01, on macOS 27.0.1. The version was read just before the restart in step 3.

| | |
|---|---|
| Version of Claude Desktop | 20.12914.0 |
| Does the view show? | Yes |
| Does the button reach the second tool? | Yes: "The server answered press 1 at 13:46:47" |
| When asked to call the second tool itself, does Claude lack it? | Yes: it was offered `open_trial` and nothing else |
| Does a link opened from the view open in the browser? | Yes |

The view showed without any change to the server, so the spec stands as it is.

One thing to build for: Claude Desktop ran two copies of the server, and the log that had the press did not have the call that opened the view. So a press may reach another copy than the one Claude spoke to. Keep nothing in the server's memory that one leaves for the other.
