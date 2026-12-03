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

### R8: With an ordinary `gh` from 1.10.0 on, listing and opening mean what they meant before

On a machine where `gh pr list` and `gh pr create` work, with `asdlc.gh` unset, the open pull requests are the same rows `pr list` gave, `(branch, number, link, draft)` for each, and the draft opened is the same draft against `main` with its link handed back. No gh newer than 1.10.0 is needed: 1.10.0 is the first gh whose `api` fills `{owner}` and `{repo}` in a route, and `--paginate`, `-X`, `-f` and `-F` are all there in it. `--slurp`, which came in gh 2.48.0, is not used.

## Design

All of it is in `src/asdlc/io/github.py`, behind the two functions `cli.py` calls. Nothing in `domain`, `presentation` or `cli.py` changes: `open_pulls` still hands back `(branch, number, link, draft)` rows or None, and `open_draft` still hands back a `Ran` whose `out` is the link.

- `open_pulls` runs `<program> api --paginate repos/{owner}/{repo}/pulls?state=open&per_page=100`. gh fills `{owner}` and `{repo}` from the checkout it runs in, as `pr list` found the repository. Each row is read from REST's names: `head.ref`, `number`, `html_url` and `draft`.
- `--paginate` fetches every page (R3). gh 2.89.0 prints the pages as one JSON array. A gh that prints one array for each page, back to back, is read as well: the answer is one JSON array or several in a row, and anything else is None (R4). `--slurp` is not used, because it came in gh 2.48.0 and an older gh would fail on every call (R8). gh before 1.10.0 fills only `:owner` and `:repo`, not `{owner}` and `{repo}`, which is why 1.10.0 is the oldest gh R8 promises.
- `open_draft` runs `<program> api -X POST repos/{owner}/{repo}/pulls -f title=... -f head=<branch> -f base=main -f body=... -F draft=true`, and reads `html_url` from the JSON it prints (R6). `-f` sends the title and body as plain strings, so a body that starts with `@` is not read as a file name. A response that is not JSON or has no link is a failure, as a `pr create` that printed no link is today.
- `set_ready` is not changed (R7). GitHub's REST API has no route that marks a pull request ready or turns it back into a draft; only GraphQL does.
- The stand-in for `gh` in `tests/conftest.py` answers the two `api` calls, keeps the pull requests it holds in REST's shape, and still answers `pr ready` and `pr comment`. `pull_row`, `write_pulls` and `held_pulls` follow the new shape. `tests/io/test_github.py`, `tests/test_cli.py`, `tests/test_task_start.py` and `tests/test_walk.py` move to the new calls. No eval scaffold copies the stand-in today, so none changes.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: Besides `asdlc task start`, which commands that list or open pull requests are in scope?
- answer: answered

All of them. From the code: every command that lists or opens pull requests goes through `open_pulls` and `open_draft` in `src/asdlc/io/github.py`, so changing those two covers each one, and no command is special-cased (R1, R2). From Bruk: the reading that all of them are in scope was proposed by the session coordinating this work, not by him. On 2026-12-02 he was shown it, set out as that session's answers to the intent's questions, as "scope: all PR-listing commands", and chose to have this spec merged with it.

### Q2: Is marking a pull request ready for review in scope?
- answer: answered

No. From the intent and the code: GitHub's REST API has no route for it, so `set_ready` stays on `gh pr ready` (R7). From Bruk: the reading was proposed by the coordinating session; on 2026-12-02 he was shown it as "marking ready: out", and chose to have this spec merged with it. What that leaves broken is C1.

### Q3: What must not break?
- answer: answered

From Bruk: the reading was proposed by the coordinating session; on 2026-12-02 he was shown it as "must not break: laptop gh, asdlc.gh, 100+ PRs", and chose to have this spec merged with it. Those are asdlc on a laptop with ordinary `gh` (R8), the `asdlc.gh` setting (R5), and every open pull request past 100 (R3). From the code, and not in what he was shown: what `open_pulls` and `open_draft` hand back today stays as it is, None when the answer is missing (R4) and the link and nothing else (R6); and the layer rules, which `tests/test_layers.py` checks.

### Q4: How will the requester judge that it worked?
- answer: answered

In a Claude Code remote session, with `asdlc.gh` unset, the working tree's asdlc lists the open pull requests and opens a draft pull request for real. From Bruk: the reading was proposed by the coordinating session; on 2026-12-02 he was shown it as "proof: works here with no stand-in", and chose to have this spec merged with it.

## Areas of concern

### C1: A draft cannot be marked ready from a Claude Code remote session
- owner: Bruk Habtu
`asdlc task stop` (building-a-task.R17, task 06) will not be able to mark a pull request ready, or make it a draft again, from a Claude Code remote session. It is built on `set_ready`, which runs `gh pr ready`, and GitHub has no REST route that does either: only GraphQL does, and a remote session blocks GraphQL. This spec does not fix that. Until something does, a draft `task start` opens in a remote session is marked ready on github.com or from a machine where `gh pr ready` works, and GitHub will not merge a draft. Proposed: accept this here, and give `task stop` in remote sessions an intent of its own if it matters.

### C2: An installed plugin does not pick this up until its version changes
- owner: Bruk Habtu
`plugins/asdlc/scripts/install` installs the package once for each version of `plugin.json`, and that has been `2.0.0-dev` through every change so far. A checkout installs from its working tree each session and does get it. Proposed: follow what earlier changes did and leave the version alone; changing it is a release decision.
