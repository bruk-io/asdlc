---
kind: intent
author: asdlc-loop
---
# Intent: eval new reads .asdlc/checks before it fetches

## Problem

`asdlc eval new` reads `.asdlc/checks` from main before it fetches from the remote. In a clone whose `origin/main` is older than the commit that added the file, on b49325c:

- `asdlc eval new x --pr 146` exited 1 with "main has no .asdlc/checks, so there is nothing to judge a run by".
- `origin/main` was the same commit afterwards, so nothing had been fetched, and a rerun fails the same way until something else fetches.

From reading `eval_new` in `src/asdlc/cli.py`, and not run: when the checks have changed on the remote since the last fetch, the case is written with the old check lines.

## Proposed outcome

- In a clone that has not fetched since `.asdlc/checks` was added or changed on the remote's main, `asdlc eval new` writes the case with the checks that are on the remote's main.
- It does so without anyone running `git fetch` first.

## Affected users and systems

People and agents who draft eval cases with `asdlc eval new`.

## Constraints

- `eval new` still works in a repository with no remote.
- A fetch that fails does not stop `eval new`, and the person is told that what it read is as of the last fetch.

## Open questions
