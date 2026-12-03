---
kind: spec
policies: []
---
# Spec: Start a task from a Claude Code remote session

## Requirements

### R1: asdlc lists the open pull requests in a Claude Code remote session

With `asdlc.gh` unset, a command that reads the open pull requests, such as `asdlc task list`, gets them in a session where `gh pr list` fails and `gh api` works.

### R2: `asdlc task start` opens its draft pull request in a Claude Code remote session

With `asdlc.gh` unset, in a session where `gh pr create` fails and `gh api` works.

### R3: Every open pull request is read, however many there are

More than 100 open pull requests are all read, not the first page alone.

### R4: An answer that is missing still reads as missing, not as no pull requests

When the program fails, is not there, or prints something that is not the list asked for, the open pull requests are None, as they are today.

### R5: The program `asdlc.gh` names is the one that is run

For listing and for opening alike, and `gh` when the key is not set.

### R6: Opening a draft gives back its link and nothing else

When it fails, it gives what the program said, as it does today.

### R7: Marking a pull request ready or a draft again is unchanged

`set_ready` still runs `pr ready`, and `src/asdlc/io/github.py` says, where `set_ready` is, why it does not use a REST route.

## Design

All of it is in `src/asdlc/io/github.py`, behind the two functions `cli.py` calls. Nothing in `domain`, `presentation` or `cli.py` changes: `open_pulls` still hands back `(branch, number, link, draft)` rows or None, and `open_draft` still hands back a `Ran` whose `out` is the link.

- `open_pulls` runs `<program> api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100`. gh fills `{owner}` and `{repo}` from the checkout it runs in, as `pr list` found the repository. Each row is read from REST's names: `head.ref`, `number`, `html_url` and `draft`.
- `--paginate` fetches every page (R3). gh 2.89.0 prints the pages as one JSON array. A gh that prints one array for each page, back to back, is read as well: the answer is one JSON array or several in a row, and anything else is None (R4). `--slurp` is not used, because it came in gh 2.48.0 and an older gh would fail on every call.
- `open_draft` runs `<program> api -X POST repos/{owner}/{repo}/pulls -f title=... -f head=<branch> -f base=main -f body=... -F draft=true`, and reads `html_url` from the JSON it prints (R6). `-f` sends the title and body as plain strings, so a body that starts with `@` is not read as a file name. A response that is not JSON or has no link is a failure, as a `pr create` that printed no link is today.
- `set_ready` is not changed (R7). GitHub's REST API has no route that marks a pull request ready or turns it back into a draft; only GraphQL does.
- The stand-in for `gh` in `tests/conftest.py` answers the two `api` calls, keeps the pull requests it holds in REST's shape, and still answers `pr ready` and `pr comment`. `pull_row`, `write_pulls` and `held_pulls` follow the new shape. `tests/io/test_github.py`, `tests/test_cli.py`, `tests/test_task_start.py` and `tests/test_walk.py` move to the new calls. No eval scaffold copies the stand-in today, so none changes.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: Besides `asdlc task start`, which commands that list or open pull requests are in scope?
- answer: answered

All of them. Every command that lists or opens pull requests goes through `open_pulls` and `open_draft` in `src/asdlc/io/github.py`, so changing those two covers each one, and no command is special-cased (R1, R2). This answer is the reading of the session coordinating this work for Bruk on 2026-12-02, not his words; he overrules it by correcting this spec before he merges it.

### Q2: Is marking a pull request ready for review in scope?
- answer: answered

No. GitHub's REST API has no route for it, so `set_ready` stays on `gh pr ready` (R7). Its effect on `task stop` is C1. Same source as Q1.

### Q3: What must not break?
- answer: answered

asdlc on a laptop with ordinary `gh` (Design: `--paginate` without `--slurp`); the `asdlc.gh` setting (R5); what `open_pulls` returns, None when the answer is missing (R4) and every pull request past 100 (R3); `open_draft` returning the link and nothing else (R6); and the layer rules, which `tests/test_layers.py` checks. Same source as Q1.

### Q4: How will the requester judge that it worked?
- answer: answered

In a Claude Code remote session, with `asdlc.gh` unset, the working tree's asdlc lists the open pull requests and opens a draft pull request for real. Same source as Q1.

## Areas of concern

### C1: A draft cannot be marked ready from a Claude Code remote session
- owner: Bruk Habtu
`task start` opens a draft. Marking it ready is GraphQL only, so from a remote session it has to be done on github.com or from a machine where `gh pr ready` works, and GitHub will not merge a draft. `task stop` is not built yet, and building-a-task.R17 has it mark the pull request ready or make it a draft again; built on `set_ready`, it will fail in a remote session. Proposed: accept this here, and give `task stop` in remote sessions an intent of its own if it matters.

### C2: An installed plugin does not pick this up until its version changes
- owner: Bruk Habtu
`plugins/asdlc/scripts/install` installs the package once for each version of `plugin.json`, and that has been `2.0.0-dev` through every change so far. A checkout installs from its working tree each session and does get it. Proposed: follow what earlier changes did and leave the version alone; changing it is a release decision.
