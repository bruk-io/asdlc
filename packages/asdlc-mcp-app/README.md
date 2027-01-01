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

Not run yet.

| | |
|---|---|
| Version of Claude Desktop | |
| Does the view show? | |
| Does the button reach the second tool? | |
| When asked to call the second tool itself, does Claude lack it? | |
| Does a link opened from the view open in the browser? | |
