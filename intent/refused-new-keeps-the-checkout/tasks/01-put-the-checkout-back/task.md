---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5]
size: 3
---
# Task: Put the checkout back when a new command refuses after it switched

## What to build

Step 1 of `intent/refused-new-keeps-the-checkout/plan.md`. `intent new`, `spec new`, `plan new` and `task new` switch to the document's branch before they can refuse (the document exists, `--step` is not a step of the plan, git cannot make the commit that records an intent's start). A refusal has to leave the checkout where it was, with no branch the command made. The requirements are in `intent/refused-new-keeps-the-checkout/spec.md`.

In `src/asdlc/cli.py`:

- Add one context manager beside `_put_back`, built with `contextlib.contextmanager`, that takes `root` and the document's branch. On entry it notes `git.position(root)` and whether `git.has_branch(root, branch)`. When its body raises any `BaseException`, it calls `_put_back(root, position, branch, made=<the branch was not there on entry>)` and raises the same error again, so the exit status and the message stand.
- `_put_back` works as it does today. Its docstring speaks of a start or a resume; make it cover a `new` command too.
- Split `_start` in two: one function gets onto the branch, writes the document and returns its path, raising "already exists" as now; the other prints the note and the path. Printing stays outside the context manager, so that a failure to print after the document is written does not switch away from the branch or delete it.
- `intent_new`, `spec_new`, `plan_new` and `task_new` each run everything from their first `_on_branch` to the write inside the context manager, then print. For `intent_new` that covers `_record_start`. For `task_new` it covers reading the documents and the `--step` refusal. Refusals that come before `_on_branch` stay as they are.
- `intent_close` calls the two halves of `_start` without the context manager, so it behaves as it does today.

In `tests/test_cli.py`, use the `repository` fixture, whose `main` holds `intent/claims/intent.md`. Each refusal test notes the checkout and the local branches with their commits (`git for-each-ref refs/heads`) before the command and compares them after it, and asserts the exit status and the message on stderr. Documents a case needs on `main` are put there with `commit_files` from `tests/conftest.py`. The cases are:

- From `main`, with the document's branch not there: `intent new claims` on the existing intent; `task new` with a `--step` the plan has not got; `intent new` when git cannot tell who commits (extend `test_intent_new_writes_nothing_when_git_cannot_tell_who_commits`); `spec new` and `plan new` on documents that exist.
- The same refusals with the document's branch there already, holding a commit of its own, except `intent new` when git cannot tell who commits. On a branch with a commit of its own `_record_start` returns without committing, so that command is not refused: it writes the document.
- `intent new` when git cannot tell who commits, with the `intent/<slug>` branch there already and no commit ahead of `main`, where `_record_start` still tries to commit. The branch stays at the same commit.
- One of these refusals on a checkout that is on no branch.
- A success from `main` for each of `spec new`, `plan new` and `task new`. The existing success test for `intent new` covers that command.

Take care that:

- `made` is read before `_on_branch`, or a branch that was there already could be deleted with `git branch -D`.
- When git will not switch back, `_put_back` warns and leaves the branch. That is the spec's design; do not change it.
- The spec of `new-commands-honour-nested-root` changes the same four commands, adding a refusal before the switch. If it has been built by then, keep that check ahead of the context manager.

## Done when

- From `main`, each refusal listed above leaves the checkout on the same branch, and a refusal on no branch leaves it on the same commit.
- After a refusal where the document's branch was not there, it is still not there.
- After a refusal where the document's branch was there, every local branch is at the commit it was at.
- `intent new`, `spec new`, `plan new` and `task new` that succeed end on the document's branch with the file written.
- A refusal for an existing document or for a commit git cannot make exits 1, one for a bad `--step` exits 2, and each says why on stderr.
- `intent close` behaves as it did, and `just check` passes.
