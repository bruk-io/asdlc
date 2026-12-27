---
kind: spec
---
# Spec: Spec, plan and task commands refuse a just-merged document because nothing fetches first

## Requirements

In R1 to R4, "without `git fetch`" means a clone that fetches the remote's `main`, has not fetched since the merge, and in which nobody runs `git fetch`. The branch the command makes is not already there.

### R1: `asdlc spec new` starts without `git fetch` once the intent is merged on the remote

It exits 0, the branch `spec/<slug>` holds the remote's `intent.md`, and the path of the new `spec.md` is printed.

### R2: `asdlc plan new` starts without `git fetch` once the document before the plan is merged on the remote

This holds for both targets: `<slug>`, after the merge of `spec.md`, and `<slug>/<task>`, after the merge of the task's `task.md`.

### R3: `asdlc task new` starts without `git fetch` once the plan is merged on the remote

It exits 0 and writes the `task.md`, cut from the step of the remote's plan.

### R4: `asdlc branch new` starts without `git fetch` once the document the branch builds on is merged on the remote

### R5: In a repository with no remote, the four commands do what they do today

The four are `spec new`, `plan new`, `task new` and `branch new`. Each reads the local `main`, exits as it does today and says nothing about a fetch.

### R6: When the fetch fails, the four commands carry on with what was last fetched

A command whose document is in what was last fetched starts and exits 0. A failed fetch is not itself a reason to refuse.

### R7: When the fetch fails, each of the four commands says that what it read may be out of date

stderr holds "could not fetch from the remote, so this is as of the last fetch". It does so when the command then refuses, ahead of the reason, and also with `-q`. stdout is unchanged.

### R8: The fetch of the four commands never asks for credentials and gives up after 20 seconds

## Design

`src/asdlc/cli.py` already has `_fetched(options, must)`, which `task list` and `task show` call with `must=False`. It does nothing without a remote named `origin`, and when the fetch fails it prints the warning of R7 and carries on. `fetch` in `src/asdlc/io/git.py` runs `git fetch --prune origin` with `GIT_TERMINAL_PROMPT=0`, no terminal, and a limit of 20 seconds shared by its tries.

- `spec_new`, `plan_new`, `task_new` and `branch_new` in `src/asdlc/cli.py` call `_fetched(options, must=False)` once the repository is found, and before anything reads `main`. For the first three that is before `_on_branch`, and for `branch_new` before `git.documents_on`. The docstring of `_fetched` no longer speaks of `task` commands alone.
- They fetch on every run, including one that finds its branch already there. That keeps one rule for the four commands, at the cost of a fetch that is not needed in that case.
- Nothing else changes in what they read. `git.base` already gives `origin/main` when there is one, so after the fetch `waiting` in `src/asdlc/domain/guard.py` sees what is merged, and the new branch is made from it.
- A branch that already exists is switched to as today. It is not moved or merged.
- `asdlc intent new` is not changed here (C1). `intent close` is not named by the intent and is not changed (C2).
- No skill changes: each already runs the command and stops when it refuses.
- Tests sit in `tests/test_cli.py`, on a real remote and clone, since what is checked is git's own behaviour.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The commands still work in a repository with no remote, and when the fetch fails. | R5 and R6. `_fetched` with `must=False` skips the first and carries on after the second |
| A fetch never asks for credentials and gives up after a time limit, as for the task commands. | R8. It is the same `fetch` the `task` commands use |

## Open questions from intent

### Q1: Should `asdlc intent new` fetch too?
- answer: carried

The intent's outcomes do not name it, and nobody was asked for this spec. Carried to C1.

### Q2: The spec of `building-a-task` says `asdlc branch new` is not changed. Does that hold beyond that intent?
- answer: answered

From the intent. Its proposed outcome names `branch new` among the commands that start without anyone running `git fetch`, so this intent changes it (R4). The sentence in `building-a-task`'s spec is in its design and is no requirement, so nothing is replaced.

## Areas of concern

### C1: `asdlc intent new` would be the one command starting a document that does not fetch
- owner: asdlc-loop

In a clone that is behind, `intent new` makes `intent/<slug>` from an older `main`. From reading `intent_new` in `src/asdlc/cli.py`, it can also miss that the slug, or the parent, was closed on the remote. The intent's problem is about the document after a merge, and its outcomes leave this command out. Proposed: fetch there too, the same way, as a requirement added to this spec if the owner wants it. As written, it is not changed.

**Decided 2026-12-25 by an agent in the owner's place:** `intent new` is not changed, and no requirement is added. The intent's outcomes leave it out. That it does not fetch is left to be captured as its own intent.

Not taken: a requirement here that `intent new` fetches too.

### C2: `asdlc intent close` can refuse a just-merged intent for the same reason
- owner: asdlc-loop

`intent_close` asks `waiting` against `main` as last fetched, so from reading the code it can say a merged `intent.md` is not on `main` yet. This was not run. The intent does not name the command. Proposed: leave it, unless the owner wants it in this spec.

**Decided 2026-12-25 by an agent in the owner's place:** `intent close` is left as it is. The intent does not name it, and what it does today is refuse, which lets nothing through.

Not taken: fetching in `intent close` as part of this spec.

### C3: A clone that does not fetch the remote's `main` is still refused
- owner: asdlc-loop

The fetch follows the clone's own fetch settings. A clone made with `--single-branch` of another branch does not bring `main` in, so R1 to R4 are not stated for it, although the intent's outcome speaks of any clone that has not fetched. Proposed: accept this. Bringing in a branch the clone was not set up to fetch is a choice for the owner.

**Decided 2026-12-25 by an agent in the owner's place:** accept the limit. R1 to R4 stay stated for a clone that fetches the remote's `main`, and a clone that does not is refused as today.

Not taken: fetching `main` by name in a clone that was not set up to bring it in.
