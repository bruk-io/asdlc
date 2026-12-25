# asdlc-board

A read-only progress board for an [asdlc](../asdlc) project, drawn beside the chat by a Claude Code mod.

## Load it

```
claude --plugin-dir /path/to/asdlc/plugins/asdlc-board
```

It is not listed in the marketplace. Then:

| Command | Opens |
| --- | --- |
| `/board` | the board |
| `/board full` | the board over the whole window, for five columns side by side |
| `/board <slug>` | one intent |

Start the session at the top of a repository with a main branch. The board asks about the session's project root; if every list comes back empty there, it asks again at the top of the git repository.

## What it shows

Cards are intents waiting for a document, and tasks, in the columns NEEDS DOC, READY, CLAIMED, IN REVIEW and DONE. Below 100 columns they stack: IN REVIEW, READY, CLAIMED, NEEDS DOC, DONE.

| Key | Does |
| --- | --- |
| `1`-`9` | open a card |
| `v` | switch between the board and the intents view |
| `b` | go back from a card |
| `r` | read again |
| `d` | show or fold waiting tasks and built intents; on an intent card, done tasks and built requirements |
| `y` | on a card, copy the next command, PR link or branch |
| Esc | close |

Keys work while the pane holds the keyboard. `y` only copies; nothing is run.

## What it reads

It learns about asdlc only by running `asdlc`, and only these commands: `task list`, `intent list`, `requirement list --all`, `document check`, and `-h` to find the command. It also runs `git rev-parse --verify` to see which main the tasks come from, to see the checkout's branch (the board warns off `main`), and, when every list is empty, `git rev-parse --show-toplevel`. `task list` runs `git fetch --prune`, which updates remote-tracking refs.

It reads again every 60 seconds, and after a turn of the main session if the last read started over 20 seconds ago, only while the board is up.

It looks for the command in this order: the plugin's `command` option, the session's copy that the asdlc plugin makes under `$TMPDIR` (or `/tmp`), then `asdlc` on `PATH`. A configured command that does not run is passed over, and the board says so with the reason.

## Limits

- Open intent, spec, plan and tasks pull requests are not shown: asdlc's JSON does not report them.
- Intents and requirements come from the checkout; tasks come from `origin/main`, from local `main` when there is no `origin/main`, and from the working files when there is neither (the board warns). On a branch, unmerged documents look accepted, and a checkout behind `main` shows old ones; the board warns when the checkout is not on `main`.
- Without a working `gh`, no task shows as in review. The board shows the review count and missing PR links as unknown.
- Measures are not shown.

## Develop

```
claude plugin validate plugins/asdlc-board
claude plugin test plugins/asdlc-board
```

To type-check, use TypeScript 5.4 or newer with the `tsconfig.json` in the header of the engine's type declarations.
