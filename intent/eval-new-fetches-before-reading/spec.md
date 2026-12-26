---
kind: spec
---
# Spec: eval new reads .asdlc/checks before it fetches

## Requirements

R1 and R2 are about a clone whose fetch brings in the remote's `main`. See C1.

### R1: In a clone that has not fetched since `.asdlc/checks` was added on the remote's `main`, `asdlc eval new` writes the case with those checks

Nobody runs `git fetch` first.

### R2: In a clone that has not fetched since `.asdlc/checks` changed on the remote's `main`, the case `asdlc eval new` writes holds the new check lines

Nobody runs `git fetch` first.

### R3: In a repository with no remote, `asdlc eval new` writes the case with the checks on its own `main`

It gives no warning about a fetch.

### R4: When the fetch fails, `asdlc eval new` goes on with what was last fetched

A fetch that fails is not by itself a reason to exit non-zero or to write no case. The command's other refusals stay: with no `.asdlc/checks` in what was last fetched, it still exits 1.

### R5: When the fetch fails, `asdlc eval new` says on stderr that what it read is as of the last fetch

## Design

`eval_new` in `src/asdlc/cli.py` reads `.asdlc/checks` with `git.file_at` and only then calls `_fetched(options, must=False)`. The call moves up: after the check of the case's name, and before `_repository` and the read of the checks. `_repository` has to come after it too, because `git.base` in `src/asdlc/io/git.py` answers `origin/main` or the local `main` by which of them exists when it is asked.

It is one fetch, as now, so what comes later (the merge of the pull request) is read after it as it is today.

`_fetched` already does the rest, and is used as it is. It does nothing when there is no remote named `origin` (R3). When `git.fetch` fails and `must` is false, it prints "Warning: could not fetch from the remote, so this is as of the last fetch" on stderr and returns (R4, R5). `git.fetch` never asks for credentials and gives up after its time limit. Its docstring names only the `task` commands, and is changed to cover `eval new`.

No new decision is made, so nothing is added to `domain`. What is checked is what git does with a fetch, so the tests are in `tests/test_cli.py`, on a real repository with a remote.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| `eval new` still works in a repository with no remote. | R3: `_fetched` does not fetch when there is no `origin`. |
| A fetch that fails does not stop `eval new`, and the person is told that what it read is as of the last fetch. | R4 and R5: `_fetched` with `must=False` warns on stderr and carries on. |

## Open questions from intent

## Areas of concern

### C1: A clone whose fetch settings leave out `main` does not learn of new checks
- owner: asdlc-loop

`git.fetch` fetches by the clone's own settings. A clone made with `--single-branch` on another branch does not bring `origin/main` that way, and the fetch still succeeds, so nothing warns. In such a clone R1 and R2 do not hold: `eval new` reads whatever `main` it already has, or finds none. This was seen with `git fetch --prune origin` itself, and `eval new` was not run in such a clone.

The proposal is to accept that limit, and to read R1 and R2 as covering clones whose fetch brings the remote's `main`. The other way is to have `eval new` fetch `main` by name with `git.fetch_branch`, which is more than the intent's reproduction needs. The requirements are written as the intent has them, so whoever decides has to change them or the design.

The owner is the intent's author, because the intent names no person or team.

**Decided 2026-12-25 by an agent in the owner's place:** accept the limit. R1 and R2 are narrowed, above, to a clone whose fetch brings in the remote's `main`.

Not taken: having `eval new` fetch `main` by name with `git.fetch_branch`.
