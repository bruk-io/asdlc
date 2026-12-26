---
kind: task
step: 2
delivers: [R1, R3]
depends: [01-say-whether-a-repository-uses-asdlc]
size: 3
---
# Task: The hook before git push and branch check ask whether the repository uses asdlc

## What to build

Step 2 of the plan. It uses `uses_asdlc` in `src/asdlc/domain/guard.py` and the history read in `src/asdlc/io/git.py`, both built by task `01-say-whether-a-repository-uses-asdlc`.

- In `src/asdlc/cli.py`, `_guard_hook` and `branch_check` ask `uses_asdlc` before they call `guard`. They read the history only when `git.documents_on(root, ref)` is empty.
- `_guard_hook` returns with no output when the answer is no. A repository with no `main` is let through as now.
- `branch_check` gives an empty listing and exits 0 when the answer is no, so it prints what a clean branch prints today, with each flag. On a detached `HEAD` with no branch named, it does that instead of the usage error. A named branch that does not exist is still status 3. A repository with no `main` still exits 4.
- A push whose folder cannot be worked out is to be refused (the spec's C2). The intent `guard-ignores-cd` changes `_guard_hook` too. If it has been built by the time this is, apply `uses_asdlc` to every push the hook judges, and keep its refusal of a push whose folder cannot be worked out.
- A wrong "no" lets every push of a repository that uses asdlc through unjudged. This is the riskiest step of the plan.

A folder named `intent/` on `main` that is not asdlc's still counts as using asdlc (C3).

## Done when

- In `tests/test_cli.py`, on a repository whose `main` has no `intent/` and whose history holds no document, the guard hook, through `guard_hook`, is silent for an unrelated file on a `spec/`, `plan/`, `tasks/`, `task/`, `change/`, `close/` and `intent/` branch.
- On that repository `asdlc branch check` prints nothing and exits 0, on a detached `HEAD` too.
- On a repository whose `main` has no `intent/` and whose `spec/<slug>` branch adds a spec and another file, the hook still refuses, with the reason given today.
- The history is read only when `main` holds nothing under `intent/`.
- The guard tests already in `tests/domain/test_guard.py` and `tests/test_cli.py` pass unchanged.
- `just check` exits 0.
