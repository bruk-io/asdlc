---
kind: spec
policies: [claudecode-authoring:authoring-hooks, claudecode-authoring:authoring-memory, claudecode-authoring:choosing-extension-types]
---
# Spec: Review intents and other asdlc documents in Claude Desktop

## Requirements

"The app" is the MCP server and the view it shows in Claude Desktop. An "item" is an open pull request against `main` whose branch adds asdlc documents: `intent/`, `spec/`, `plan/`, `tasks/` or `close/`. "The owner" is the one person an installed or deployed app belongs to.

### R1: The app lists every item in the repository, with its kind, title and state

The state says whether the item waits for the owner or was sent back (R12).

### R2: The owner can open an item and read each document in it, whole, in Claude Desktop

A `tasks/` item can hold several documents. A revision of an accepted document also shows what changed from the one on `main`.

### R3: The owner can read any document that is on `main` in the app

### R4: The marks that asdlc reads in a document are highlighted

They are requirement, question, concern and step headings, the property lines under them (`replaces`, `answer`, `owner`, `delivers`, `intent`), the frontmatter and the ids of requirements wherever the text names one. Each kind of mark looks different from the others and from plain text.

### R5: What `asdlc document check` finds wrong with a document is shown with it

### R6: A mention of a requirement, question, concern, step, intent or task is a link that opens it in the app

An id with no intent in front, such as `R3`, goes to the document's own intent. A mention of something that does not exist is not a link. Text inside a code fence is not linked.

### R7: A mention of a file in the repository or of a pull request is a link that opens it on GitHub

### R8: An item has an accept and merge button, and pressing it merges the item's pull request into `main` under the owner's GitHub account

### R9: The button merges only the commit the owner was shown

When the branch has moved since, nothing is merged, and the app says so and shows the new text.

### R10: When an item cannot be merged, the app says why and nothing is merged

Examples are a check that failed or has not finished, a conflict with `main`, and a rule of the repository.

### R11: The owner can comment on an item, and the comment is on its pull request

### R12: The owner can send an item back with a reason

The reason is a comment on the pull request. The item reads as sent back until its branch has a new commit.

### R13: No tool the app gives Claude can accept, merge, comment on or send back an item

### R14: In a client that cannot show the view, the app gives the text of lists and documents and refuses to accept, comment or send back

### R15: In Claude Code, an `asdlc` command that merges an item is refused without a person's grant, as `gh pr merge` is

It is also refused when the hook that judges it cannot run.

### R16: Nothing a document or a comment holds can run as code in the view, load anything from the network, or press a button

### R17: The app learns of documents and changes them only by running `asdlc`

### R18: Using the app leaves the files, the checked-out branch and the local branches of the owner's checkout as they were

### R19: The app runs on the owner's machine, with no service of ours in between

### R20: The app can be given several repositories, and each item and document says which one it is from

### R21: The same app runs in a container in a cloud environment and does there what R1 to R18 say

### R22: A deployed app answers nobody but the owner

A request that is not signed in as the one GitHub account the deployment names gets no list, no document and no merge.

## Design

**Order of work.** Three milestones. First the app on the owner's machine with one repository (R1 to R19), then several repositories (R20), then the deployment (R21, R22). The first step of the first milestone is a trial, not a feature: see C1.

**Two parts.** The reading and deciding goes in `asdlc`, and the app only shows what it prints and passes on what the owner pressed (R17).

*In `asdlc`.* New commands, each with `--json`, using nouns and verbs the command already has:

| Command | Does |
|---|---|
| `asdlc branch list` | lists the items (R1) |
| `asdlc branch show <branch>` | gives an item's documents, commit, changes from `main`, findings, checks and comments (R2, R5, R10) |
| `asdlc document show <path>` | gives a document on `main` (R3) |
| `asdlc branch set <branch> --merged --commit <sha>` | merges the item when its branch is still at that commit (R8, R9, R10) |
| `asdlc branch set <branch> --message <text>`, with `--sent-back` to send it back | comments (R11, R12) |

- The two `show` commands give the text with its marks and links worked out: where each starts and ends, its kind, and what it points at (R4, R6, R7). `src/asdlc/domain/marks.py` (new) works them out, using the headings and properties `src/asdlc/domain/documents.py` already parses and its `fences`. So the view holds no rules about documents.
- `src/asdlc/domain/review.py` (new) decides which pull requests are items, whether one is sent back, and why one cannot be accepted. `cli.py` reads once, asks it, then acts, as `asdlc task start` does.
- `src/asdlc/io/github.py` gains one pull request in full, its comments, and the merge. They use REST, as listing does, so they work where GraphQL is blocked. The merge sends the commit, and GitHub refuses when the branch has moved (R9). It makes a merge commit, which is what `src/asdlc/domain/tasks.py` reads to tell what is merged. Comments go through the `comment` that is there.
- Documents are read from git's refs after a fetch, as `document_texts_at` in `src/asdlc/io/git.py` does, never by switching branch (R18).
- Sending back is a comment whose last line names the commit, `asdlc: sent back <sha>`. It is not a GitHub "request changes" review, because GitHub does not let the account that opened a pull request review it that way, and agents open them under the owner's account. It does not make the pull request a draft either, because only GraphQL can.
- `src/asdlc/domain/merge.py` reads `asdlc branch set` with `--merged` as a merge, so the gate in front of Claude's Bash commands refuses it without a grant (R15). The flag holds the word `merge` on purpose: when the gate cannot run `asdlc`, `plugins/asdlc/scripts/run-gate` refuses only a command in which it finds `merge`, `push` or the like, and would let an `--accepted` through. No hook is added and `hooks.json` does not change.

*The app.* It is an MCP server because it has to draw in Claude Desktop, where there is no shell. Claude Code goes on using the `asdlc` command and needs no server. `packages/asdlc-mcp-app/` (new), an isolated Python package named `asdlc-mcp-app`, built on the MCP Python SDK (`mcp`). It has its own dependencies, lockfile, environment and tests, and `asdlc` stays where it is. It is separate because click is the only runtime dependency `asdlc` may have. It runs `asdlc` as a program and imports nothing from it.

- Tools Claude can see: one that opens the app on the list or on an item, one that gives the list as text, and one that gives a document as text. Each answers in text too (R14), and with one list or one document at a time, so an answer stays small.
- Tools only the view can call: accept, comment and send back, marked `visibility: ["app"]`. The MCP Apps specification says a host must not put such a tool in the agent's list. The server also refuses them when the client has not said it supports MCP Apps (R13, R14).
- The view is one HTML file with its script and styles inside it, built from TypeScript with `@modelcontextprotocol/ext-apps`. The specification's default policy for a view allows no network, and the app asks for nothing wider (R16). Every piece of a document is set as text, never as HTML, and HTML written in a document is shown as it is written. Links to GitHub are opened by asking Claude Desktop to (R7).
- On the owner's machine Claude Desktop starts it over stdio, with the path of a checkout. `asdlc` uses the owner's own `git` and `gh` sign-in (R8, R19).
- Every call names its repository from the start, though the first milestone is given only one, so R20 adds no change to the tools.

*Deployed.* A container holding the app, `asdlc`, `git` and `gh`, which clones the repository when it starts and keeps nothing that is not on GitHub. It speaks Streamable HTTP. On Cloudflare that is a Cloudflare Container with a Worker in front. The app cannot run in a Worker alone: `asdlc` starts `git` and `gh` as programs and needs Python 3.15, and Python Workers run on Pyodide, at 3.14 at the newest. Sign-in is OAuth with GitHub, and only the account the deployment names is let in (R22). Merges use that person's own token, limited to the repository and kept as a secret of the deployment.

**Checks.** Decisions get unit tests in `tests/domain`, commands get tests in `tests/`, and the app gets tests of its own against a stand-in `asdlc`. CI runs them all and checks that the built view matches its source. `README.md` says how to set the app up, and `packages/asdlc-mcp-app/README.md` (new) how it is laid out. `CLAUDE.md` gains one line, the command that checks the app, and nothing that can be read from the code.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The app is driven with the `asdlc` command. | R17. The app is a separate package that runs `asdlc` and imports nothing from it. |
| The same app works both locally and deployed. | R19 and R21. One package, started over stdio or over HTTP. |
| For now, only a person can accept and merge through the app, never Claude. | R13 and R14 in the app, and R15 for the command under it. C2 says what this rests on. |
| For now, a deployed app belongs to one person: it is their own deployment and it uses their GitHub account. | R8 and R22. A deployment names one GitHub account and holds that person's token. |

## Open questions from intent

### Q1: Besides requirements, what is highlighted, and which assets are linked?
- answer: answered

From the code: R4 highlights what `src/asdlc/domain/documents.py` reads in a document. R6 links what documents cite by id, which are requirements, questions, concerns, steps, intents and tasks. R7 adds files and pull requests, which the documents in `intent/` also name. The owner can add to or cut either list before merging this.

### Q2: Are pull requests that hold code reviewed in the app too, or only the ones that hold asdlc documents?
- answer: carried

Carried to C3.

## Areas of concern

### C1: Claude Desktop may not show the view of an app that runs on the owner's machine
- owner: Bruk Habtu

The MCP documentation names Claude Desktop as a client that supports MCP Apps. But a [report from November 2026](https://github.com/priyavijaikalyan2007/b2btheme/issues/136) says that on macOS it showed only text for a local server, the official example included, while VS Code showed the view. [Another](https://github.com/anthropics/claude-ai-mcp/issues/729) was a fault in the reporter's own server, and the view showed once that was fixed. Nothing was tried for this spec.

Proposed: before anything else is built, show a one-button view from a local server in the owner's own Claude Desktop, and have the button call a tool only the view can call. If it does not work, stop and come back here. The choices then are to do the deployment first, or to have the local app also open the same view in a browser. Both change this spec.

### C2: Keeping Claude from pressing the button rests partly on Claude Desktop
- owner: Bruk Habtu

The server cannot tell who called a tool. R13 relies on Claude Desktop keeping tools marked for the view away from Claude, which the specification requires of it. R15 covers Claude Code's Bash tool only, and as the README says of that gate, it stops accidents and is no sandbox. An agent with the owner's `gh` sign-in can already merge outside it. Proposed: accept this, and have the trial in C1 also check that Claude is not offered the tool.

### C3: Whether pull requests that hold code are in the app
- owner: Bruk Habtu

This is the intent's Q2. Proposed: leave them out. The requirements are written that way, so `task/` and `change/` pull requests are not items. Reading code well needs a diff view that GitHub already has. One effect to know: a small intent's plan is on its `change/` branch with the code, so that plan is accepted on GitHub and not in the app. If code should be in, this spec needs more requirements.

### C4: What "manage" covers
- owner: Bruk Habtu

The intent judges the app by whether a user can manage the artifacts the agent generates. This spec reads that as list, read, comment, send back, and accept and merge. Editing a document's text, starting an intent and starting a task from the app are not in it. Proposed: keep it so for now, and send an item back when its text should change.

### C5: A sent-back item waits until an agent reads the comment
- owner: Bruk Habtu

The app leaves the reason on the pull request and starts no agent. A session that watches the pull request picks it up, and otherwise someone has to ask for the change. Proposed: accept this for now.

### C6: A deployed app can merge to `main` and is reachable from the internet
- owner: Bruk Habtu

Claude reaches a remote server from Anthropic's cloud, so the deployment needs a public address, and it holds a token that can merge. R22 is what protects it. Proposed: a token limited to the one repository, a review of the sign-in before the first deployment, and Cloudflare Containers as the first target, which needs a paid Workers plan. The owner can name another host when that milestone starts.
