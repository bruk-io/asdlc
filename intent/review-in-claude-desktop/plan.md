---
kind: plan
---
# Plan: Review intents and other asdlc documents in Claude Desktop

## Files that change

- .github/workflows/ci.yml
- .gitignore
- CLAUDE.md
- README.md
- justfile
- src/asdlc/cli.py
- src/asdlc/domain/documents.py
- src/asdlc/domain/marks.py (new)
- src/asdlc/domain/merge.py
- src/asdlc/domain/review.py (new)
- src/asdlc/io/git.py
- src/asdlc/io/github.py
- src/asdlc/presentation/data.py
- src/asdlc/presentation/text.py
- tests/conftest.py
- tests/domain/test_marks.py (new)
- tests/domain/test_merge.py
- tests/domain/test_review.py (new)
- tests/io/test_git.py
- tests/io/test_github.py
- tests/presentation/test_data.py
- tests/presentation/test_text.py
- tests/test_gate.py
- tests/test_review.py (new)
- packages/asdlc-mcp-app/README.md (new)
- packages/asdlc-mcp-app/pyproject.toml (new)
- packages/asdlc-mcp-app/uv.lock (new)
- packages/asdlc-mcp-app/src/asdlc_mcp_app/__init__.py (new)
- packages/asdlc-mcp-app/src/asdlc_mcp_app/command.py (new)
- packages/asdlc-mcp-app/src/asdlc_mcp_app/server.py (new)
- packages/asdlc-mcp-app/src/asdlc_mcp_app/signin.py (new)
- packages/asdlc-mcp-app/src/asdlc_mcp_app/view.html (new)
- packages/asdlc-mcp-app/tests/test_command.py (new)
- packages/asdlc-mcp-app/tests/test_server.py (new)
- packages/asdlc-mcp-app/tests/test_signin.py (new)
- packages/asdlc-mcp-app/view/package.json (new)
- packages/asdlc-mcp-app/view/package-lock.json (new)
- packages/asdlc-mcp-app/view/tsconfig.json (new)
- packages/asdlc-mcp-app/view/build.ts (new)
- packages/asdlc-mcp-app/view/index.html (new)
- packages/asdlc-mcp-app/view/src/app.ts (new)
- packages/asdlc-mcp-app/view/src/markdown.ts (new)
- packages/asdlc-mcp-app/view/src/render.ts (new)
- packages/asdlc-mcp-app/view/src/style.css (new)
- packages/asdlc-mcp-app/view/src/app.test.ts (new)
- packages/asdlc-mcp-app/view/src/render.test.ts (new)
- packages/asdlc-mcp-app/deploy/Dockerfile (new)
- packages/asdlc-mcp-app/deploy/start (new)
- packages/asdlc-mcp-app/deploy/worker.ts (new)
- packages/asdlc-mcp-app/deploy/wrangler.jsonc (new)

## Order of work

Steps 1 to 6 are the first milestone, step 7 the second, and steps 8 and 9 the third. Every later step waits for step 1. After it, steps 2 and 3 come before 4, and 5 before 6.

### Step 1: Try a one-button view in the owner's Claude Desktop

Groundwork for every later step, and the trial that C1 of the spec asks for. Make `packages/asdlc-mcp-app/`, a Python package named `asdlc-mcp-app` with `mcp` as its dependency, run with `uv`. It is isolated: its own `pyproject.toml`, `uv.lock`, environment and tests, and no import from `asdlc`. So the root is not made a uv workspace, whose members share one lockfile, and the root's `pyproject.toml`, `uv.lock` and `src/asdlc/` stay where and as they are. It asks for Python 3.14 or later. `server.py` has one tool Claude can see, which opens the view, and one marked `visibility=["app"]`, both through `Apps` from `mcp.server.apps`. The view is one HTML file with a button that calls the second tool and shows what came back.

Add it to `claude_desktop_config.json` on the owner's Mac over stdio, and restart Claude Desktop. Write down in `packages/asdlc-mcp-app/README.md` the version of Claude Desktop, and yes or no to each:

- Does the view show?
- Does the button reach the second tool?
- When asked to call the second tool itself, does Claude lack it?
- Does a link opened from the view open in the browser?

It needs the owner, or an agent the owner lets use that Mac. When the first or second answer is no, or Claude has the second tool, stop: the spec changes before anything else is built.

### Step 2: Print documents on main with their marks and links

Groundwork for step 5. In `src/asdlc/domain/marks.py`, a function takes a document's text, its slug and every document it can point at, and gives the spans in it: start, end, kind, and target. The kinds are those of R4, R6 and R7. It uses `fences`, `items` and `frontmatter` in `domain/documents.py` and holds no second copy of their patterns. A target is given only when it exists.

In `cli.py`, `asdlc document list` prints every document on `main`, and `asdlc document show <path>` prints one, with its spans under `--json`. Both read through `_remote_library`, after `_fetched`. `document list` is not in the spec's table: `intent list` reads the checkout, which can be behind `main`, and R3 is about `main`. Shapes go in `presentation/data.py`, lines in `presentation/text.py`, and both commands in the README's table.

### Step 3: Print the items that wait for the owner

Groundwork for step 5. In `src/asdlc/io/github.py`, add one pull request in full by REST (commit, title, base, draft, mergeable or not, whether it comes from a fork) and the comments on one. In `src/asdlc/io/git.py`, add a fetch of `pull/<number>/head` that writes no branch, the diff of one file from where the branch left `main`, and the names of the skills at a commit.

`src/asdlc/domain/review.py` decides, on plain data:

- which open pull requests are items: base `main`, and a branch under `intent/`, `spec/`, `plan/`, `tasks/` or `close/`
- whether an item is sent back: a comment whose last line is `asdlc: sent back <sha>` names its newest commit
- why an item cannot be merged: a draft, a conflict, or a check whose latest run failed or has not finished

In `cli.py`, `asdlc branch list` and `asdlc branch show <branch>` read once, ask it, and print. `branch show` reads the documents at the pull request's commit, lints them with `library_under_policies` and `about`, and gives the spans of step 2. When GitHub gives no answer, both say so and exit 1, and never print an empty list.

### Step 4: Merge, comment on and send back an item
- delivers: R15

In `io/github.py`, add the merge, a `PUT` to the pull request's merge route with the commit and `merge_method=merge`. In `cli.py`, `asdlc branch set <branch>` takes `--merged --commit <sha>`, or `--message <text>` with or without `--sent-back`. `domain/review.py` refuses any other mix of flags, a commit that is not the branch's newest, and whatever step 3 says cannot be merged. What GitHub says when it refuses is passed on.

In the same pull request, `act` in `src/asdlc/domain/merge.py` reads `asdlc branch set` with `--merged` as `Act.MERGE`, wherever `asdlc` is among the words, so `uv run asdlc` is caught as well. The command must not reach `main` without this. `plugins/asdlc/scripts/run-gate` does not change: it finds `merge` in the flag.

### Step 5: Read items and documents in the app
- delivers: R1, R2, R3, R4, R5, R6, R7, R14, R16, R17, R18, R19

`command.py` runs `asdlc` with `--json` and `--root`, and is the only module that starts a program. Where `asdlc`, `git` and `gh` are is set in the app's configuration, because an app started from the macOS Dock does not get the shell's `PATH`.

`server.py` gets its real tools. Claude can see `open_review`, `list_items` and `read_document`, and each answers in text. The view also has tools of its own for the list, an item and a document. Each call names its repository. When `client_supports_apps` says no, `open_review` answers with the list as text.

The view is TypeScript under `packages/asdlc-mcp-app/view/`, built with `@modelcontextprotocol/ext-apps` into the one file `view.html`, which is committed and shipped in the package. `render.ts` turns a document and its spans into nodes with `textContent` only. `app.ts` has the list, an item and a document, what changed in a revision, the findings, and links: inside the app for R6, and through the host's open link for R7. The resource asks for no network origins.

Add a `check-app` recipe to the `justfile` and a job to `ci.yml`. They run ruff, mypy, pytest and the view's tests, and fail when a fresh build differs from `view.html`. `README.md` says how to set the app up, and `CLAUDE.md` gains the one line for `just check-app`.

### Step 6: Accept, comment and send back in the app
- delivers: R8, R9, R10, R11, R12, R13, R14

Three tools in `server.py` with `visibility=["app"]`: accept, comment and send back. Each refuses when `client_supports_apps` says no, then runs `asdlc branch set`. Accept sends the commit the view was showing. In `app.ts`, the accept and merge button is off while a request is under way, and is replaced by the reason when the item cannot be merged. When the branch has moved, the view loads the new text and says so.

The step ends with the owner accepting a real item in Claude Desktop.

### Step 7: Several repositories
- delivers: R20

The configuration takes more than one checkout. `list_items` covers them all, each item and document says its repository, and the view can show one or all. A repository that cannot be read is named, and the others are still shown.

### Step 8: Run the app in a container
- delivers: R21

`server.py` also runs over Streamable HTTP. `deploy/Dockerfile` holds Python 3.15, `git`, `gh`, `asdlc` and the app. `deploy/start` clones the repository the deployment names, with a token from the environment, and starts the server. Until step 9 is merged it is run only on the owner's machine, and the server refuses to listen on any address but the local one.

### Step 9: Let only the owner in, and deploy
- delivers: R21, R22

`signin.py` is an OAuth provider for the MCP SDK (`OAuthAuthorizationServerProvider`) that sends the person to GitHub and lets in the one account the deployment names, compared by its numeric id. What it has to remember between requests lives in a store outside the container, whose disk is lost when it stops. With no account configured, the server does not start on a public address. `deploy/worker.ts` and `deploy/wrangler.jsonc` put the container behind a Cloudflare Worker. `packages/asdlc-mcp-app/README.md` says how to deploy, which permissions the token needs, and how to take a deployment down.

The sign-in is reviewed before the first deployment, as C6 says. The owner makes the GitHub OAuth app, the token and the Cloudflare account, and runs the first deployment.

## Risks

- **Step 1 is the riskiest** (C1). Claude Desktop may not show a local view. It is first so that nothing else is lost if it fails.
- **Step 4 adds a command that merges.** If the gate missed it, an agent could merge without a grant, so the two land together. An agent that gets past the gate another way still can, which C2 accepts.
- **A plugin copy older than step 4** has a gate that does not know the new command. It also has an older `asdlc`, which lacks the command, but an `asdlc` a person installed by hand may have it.
- **Checks that are not required.** Step 3 treats any failed or unfinished check as a reason not to merge, which is stricter than GitHub where a check is optional.
- **Python.** On the 3.15 beta of the session that wrote this, `mcp` did not import, because of its `cryptography` dependency. On 3.14 it did. So the app does not ask for 3.15, as `asdlc` does, and step 8's image holds a Python for each if the 3.15 it installs has the same fault.
- **Two places hold the JSON shapes**, `presentation/data.py` and the app. Fields are only ever added, and step 5's tests read output that the real `asdlc` printed.
- **Step 9 is reachable from the internet and can merge** (C6).
- Sending back starts no agent (C5), and `change/` plans are not items (C3). Both are as accepted.

## Proof

Tests under `tests/` run with `just check`, and the app's with `just check-app`.

- R1: `tests/domain/test_review.py` on which pull requests are items and their state, and `packages/asdlc-mcp-app/view/src/app.test.ts` on the list shown.
- R2: `tests/test_review.py` runs `branch show` on a `tasks/` item and on a revision. `app.test.ts` shows both.
- R3: `tests/test_review.py` runs `document list` and `document show` in a checkout that is behind `main`.
- R4: `tests/domain/test_marks.py`, one case for each kind of mark, and `render.test.ts` on each kind having its own class. The owner looks at a real spec.
- R5: `tests/test_review.py` on an item with a finding, and `app.test.ts`.
- R6: `test_marks.py` on an id with and without its intent, one that does not exist, and one in a code fence. `app.test.ts` follows a link.
- R7: `test_marks.py` on a path and a pull request, and `app.test.ts` on the host being asked to open it.
- R8: `tests/io/test_github.py` on the request sent, `packages/asdlc-mcp-app/tests/test_server.py` on the command run, and the owner accepting one real item.
- R9: `tests/test_review.py` merges with an older commit and finds nothing merged. `app.test.ts` shows the new text.
- R10: `tests/domain/test_review.py`, one case for each reason, and `tests/test_review.py` on a refusal from GitHub.
- R11: `tests/test_review.py` finds the comment on the stand-in pull request.
- R12: `tests/domain/test_review.py` on a sent-back item before and after a new commit.
- R13: `test_server.py` finds no tool Claude can see that runs `branch set`, and step 1's third answer.
- R14: `test_server.py` with a client that does not support MCP Apps.
- R15: `tests/domain/test_merge.py` on the command, with and without `uv run`, and `tests/test_gate.py` with a broken install.
- R16: `render.test.ts` on a document holding a script, an image, an event handler and a button, and `test_server.py` on the view asking for no origins.
- R17: `packages/asdlc-mcp-app/tests/test_command.py` finds no other module that starts a program or opens a connection, save `signin.py` to GitHub for signing in.
- R18: `tests/test_review.py` compares the files, the checked-out branch and the local branches before and after each new command.
- R19: the trial of step 1, and the owner using the finished app over stdio.
- R20: `test_server.py` with two repositories, one of which cannot be read.
- R21: the image is built in CI and answers the same calls as the app over stdio. The owner opens the deployed one from Claude.
- R22: `packages/asdlc-mcp-app/tests/test_signin.py` with no sign-in, another account, an expired token and the owner's account. After the deployment, a request with no sign-in is refused.
