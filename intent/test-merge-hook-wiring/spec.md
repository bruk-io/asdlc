---
kind: spec
policies: []
---
# Spec: No test covers the merge hook's wiring of push destination and per-repository filtering

## Requirements

### R1: A test fails when the merge hook stops reading a folder's push destination

With `push.default=upstream` and a checked-out branch other than `main` that tracks `origin/main`, the test gives the merge hook a bare `git push` and no grant, and expects a refusal. The branch is not named `main`, so only the push destination can make the hook refuse.

### R2: A test fails when the merge hook judges a part of a command that runs in a repository that does not use asdlc

The test gives the merge hook one command and no grant. One part runs in a repository that uses asdlc and does nothing that needs a grant. Another, after a `cd`, pushes to `main` in a repository with no `intent/` on its `main`. The test expects no refusal.

### R3: The merge hook refuses and lets through the same commands after this work as before it

## Design

The two requirements are tested at two levels, after the rule in `CLAUDE.md` that a decision reached only by running a command moves to `domain`, and that a test runs real git when git's own behaviour is what it checks.

- **Push destination (R1).** What has to be right is what git answers for `@{push}` and that the answer reaches the decision. So the test is in `tests/test_cli.py`, runs `hook run merge` and uses the `remote` fixture. It sets `push.default` and the branch's upstream in that clone. `src/asdlc/io/git.py` (`push_destination`) and `_where` in `src/asdlc/cli.py` do not change.
- **Folder filter (R2).** `_merge_hook` in `src/asdlc/cli.py` drops the parts whose folder is not in `where` before it calls `acts`. That is a decision, so it moves into `acts` in `src/asdlc/domain/merge.py`: a part whose folder `where` does not hold is neither judged nor followed for a branch switch. `_merge_hook` passes `acts` every part. The test is in `tests/domain/test_merge.py`, on plain data.
- A call that carries no command, which is a GitHub merge tool, is judged as now.

R2's test covers the filter once it is in `acts`. `_where`, which decides the folders `where` holds, stays in `cli.py` and does not change.

To show R1 and R2, the change is undone by hand once for each: `_where` hands an empty destination, and `acts` judges every part. The new test must fail each time and pass with the code put back.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The merge hook refuses and lets through the same commands as now. | R3. The only source change moves the folder filter from `_merge_hook` to `acts`, and the existing merge hook tests stay as they are and pass. |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: The two cases the tests are built on have not been run end to end
- owner: asdlc-loop

The intent says neither case was run on real git, and writing this spec did not run them either. The behaviour expected in R1 and R2 is read from `_where`, `_merge_hook` and `acts`. If a new test fails on unchanged code, the hook does not do what the intent expects, and R3 would conflict with making it pass.

**Decided 2026-12-25 by an agent in the owner's place:** if a new test fails on unchanged code, stop there and bring it back to the intent's author.

Reason: R3 keeps what the hook refuses, and a fault in it is work of its own.

Not taken: changing what the hook refuses as part of this work so that the test passes.
