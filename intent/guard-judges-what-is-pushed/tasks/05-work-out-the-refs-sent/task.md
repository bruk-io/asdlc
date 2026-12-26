---
kind: task
step: 4
delivers: [R1, R2, R5, R8, R9]
depends: [02-decide-which-refs-are-judged, 04-read-what-a-push-names]
size: 5
---
# Task: Work out which refs a push sends from its words and the repository

## What to build

The second of three parts of step 4 of `intent/guard-judges-what-is-pushed/plan.md`: the decision, on plain data. Nothing calls it until task `06-guard-hook-judges-each-ref`. It is a 5 because it follows git's own rules for what a push sends, where a wrong rule can leave a branch unjudged.

In `src/asdlc/domain/guard.py`, add the function that turns a push's words (task `04-read-what-a-push-names`) and facts read from the repository into the records of task `02-decide-which-refs-are-judged`. Define the record of those facts here too: the checked-out branch or none, whether a name is a local branch or a tag, the local branches, the branches of the remote as its remote-tracking refs, the values of `remote.<name>.push`, `push.default`, `remote.pushDefault`, `branch.<name>.pushRemote`, `branch.<name>.remote` and `branch.<name>.merge`.

- `--delete`, a refspec `:<name>` and `--tags` with no refspec send no branch. `--tags` beside refspecs adds none.
- `--all`, `--branches` and `--mirror` send every local branch.
- A refspec with no `:` whose source is `HEAD` or `@`, written on the line or as a value of `remote.<name>.push`, is read as the checked-out branch going to the same name on the remote. `remote.<name>.push` and `push.default=upstream` map a branch written by its name, not `HEAD`. On a detached HEAD git refuses such a push, so it sends no branch. It is never judged as a branch called `HEAD` or `@`.
- A destination written after `:` is made a full ref by the first of these that fits, as git does:
  1. One under `refs/` is as written.
  2. One that names a ref the remote is seen to have is that ref: `x` or `heads/x` is `refs/heads/x` when the remote has the branch `x`, whatever the source.
  3. A source that is a tag puts it under `refs/tags/`, so in `git push origin v1:v1` the destination is `refs/tags/v1`.
  4. Anything else goes under `refs/heads/`. From a branch, git sends `heads/x` or `tags/x` that the remote does not have to `refs/heads/heads/x` or `refs/heads/tags/x`, so it is judged as the branch `heads/x` or `tags/x`.
- A refspec with no `:` that names a tag sends no branch. One that names a branch goes where `remote.<name>.push` maps it, else to the upstream's name when `push.default` is `upstream`, else to the same name. One that names neither is kept, so that its diff fails or git's own reading of it is judged.
- A refspec `:` sends each local branch the remote also has, and a `*` pattern each branch it matches.
- With no refspec, `remote.<name>.push` decides when it is set. Otherwise `push.default` does: `simple` (the default) and `current` send the checked-out branch to the same name, `upstream` to the upstream's name, `matching` as `:`, and `nothing` sends none. On a detached HEAD only `matching` and `remote.<name>.push` send anything.

The remote's tags are not seen, so a push from a branch to a name that is only a tag on the remote is judged as a branch of that name.

## Done when

- A function in `src/asdlc/domain/guard.py` gives the ref records from a push's words and a record of facts, and reads nothing.
- `tests/domain/test_guard.py` covers each bullet above on plain data, each of the four ways of qualifying a destination among them.
- `tests/domain/test_guard.py` shows that a bare push, a push of the current branch by name and a push of `HEAD` or `@` with no `:` give that branch and name.
