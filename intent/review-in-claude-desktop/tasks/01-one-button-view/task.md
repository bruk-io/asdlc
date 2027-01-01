---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Try a one-button view in the owner's Claude Desktop

## What to build

Step 1 of the plan, whole. It is the trial concern C1 of the spec asks for, and every later task waits for its answers.

Make `packages/asdlc-mcp-app/`, an isolated Python package named `asdlc-mcp-app`, with the module `asdlc_mcp_app` under `src/`:

- `pyproject.toml` and `uv.lock` of its own, with `mcp` as the dependency, `requires-python` at 3.14 or later, and its own settings for ruff, mypy and pytest. Nothing in it imports `asdlc`. Do not make the root a uv workspace, and leave the root's `pyproject.toml` and `uv.lock` as they are.
- `src/asdlc_mcp_app/server.py`, which runs over stdio and has two tools through `Apps` from `mcp.server.apps`: one Claude can see, which opens the view, and one marked `visibility=["app"]`, which returns a short text.
- `src/asdlc_mcp_app/view.html`, one file with a button that calls the second tool and shows what came back, and one link that asks the host to open a page on GitHub. It is written by hand here. Task 08 replaces it with a built one.
- `tests/test_server.py`, which starts the server and checks what it says about each tool.

Then, with the owner's permission, add it to `claude_desktop_config.json` on the owner's Mac and restart Claude Desktop. Write the version of Claude Desktop and the answers in `packages/asdlc-mcp-app/README.md`:

- Does the view show?
- Does the button reach the second tool?
- When asked to call the second tool itself, does Claude lack it?
- Does a link opened from the view open in the browser?

On the 3.15 beta, `mcp` did not import because of its `cryptography` dependency, and on 3.14 it did. That is why the package does not ask for 3.15.

It is a 5. The code is small, but whether Claude Desktop shows a local view is not known, and it is settled on a machine outside the repository. It is not split, because the code has no use without the trial.

## Done when

- `just check` passes, and its output is in the pull request.
- The package's own tests pass, run from `packages/asdlc-mcp-app/`, and their output is in the pull request.
- No file outside `packages/asdlc-mcp-app/` changed.
- `packages/asdlc-mcp-app/README.md` has the version of Claude Desktop and a yes or no to each of the four questions.
- When the first or second answer is no, or Claude has the second tool, the pull request says that the spec has to change before another task is started.
