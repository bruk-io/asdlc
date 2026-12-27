---
kind: plan
---
# Plan: intent new and task new move the checkout and then refuse an existing document

## Files that change

- src/asdlc/cli.py
- tests/test_cli.py

## Order of work

### Step 1: Put the checkout back when a `new` command refuses after it switched
- delivers: R1, R2, R3, R4, R5

In `src/asdlc/cli.py`:

- Add one context manager beside `_put_back`, built with `contextlib.contextmanager`, that takes `root` and the document's branch. On entry it notes `git.position(root)` and whether `git.has_branch(root, branch)`. When its body raises any `BaseException`, it calls `_put_back(root, position, branch, made=<the branch was not there on entry>)` and raises the same error again, so the status and the message stand.
- `_put_back` stays as it does its work today. Its docstring speaks of a start or a resume, and now covers a `new` command too.
- Split `_start` in two: one function gets onto the branch, writes the document and returns its path, raising "already exists" as now; the other prints the note and the path. Printing stays outside the context manager, so that a failure to print after the document is written does not switch away from the branch or delete it.
- `intent_new`, `spec_new`, `plan_new` and `task_new` each run everything from their first `_on_branch` to the write inside the context manager, then print. For `intent_new` that covers `_record_start`. For `task_new` it covers reading the documents and the `--step` refusal. Refusals that come before `_on_branch` are left as they are.
- `intent_close` calls the two halves of `_start` without the context manager, so it behaves as it does today.

In `tests/test_cli.py`, using the `repository` fixture, whose `main` holds `intent/claims/intent.md`, add the tests listed under Proof. Each refusal test notes the checkout and the local branches with their commits (`git for-each-ref refs/heads`) before the command and compares them after it, and asserts the exit status and the message. Documents a case needs on `main` are put there with `commit_files` from `tests/conftest.py`.

## Risks

- A `new` command that succeeds must not be put back. The split of `_start` is the riskiest part, as all four commands and `intent close` go through it.
- The branch is deleted with `git branch -D`. `made` has to be read before `_on_branch`, or a branch that was there already could be lost. The R3 tests cover this.
- When git will not switch back, `_put_back` warns and leaves the branch, as the spec's design says. A `post-checkout` hook that exits non-zero makes `git switch` report failure even though it switched, so such a repository could get that warning and keep the branch. This comes from git's documented behaviour and was not run.
- The spec of `new-commands-honour-nested-root` changes the same four commands, adding a refusal before the switch. Whichever is built second has to keep that check ahead of the context manager.

The spec has no areas of concern.

## Proof

All tests are in `tests/test_cli.py`, run with `uv run pytest tests/test_cli.py`, and `just check` passes.

- R1: from `main`, `intent new claims` on the existing intent; `task new` with a `--step` the plan has not got; `intent new` with git unable to tell who commits (extending `test_intent_new_writes_nothing_when_git_cannot_tell_who_commits`); `spec new` and `plan new` on documents that exist; and one of these refusals on a checkout that is on no branch. Each leaves the checkout on the same branch, or the same commit.
- R2: in the cases above where the document's branch was not there, it is not there afterwards.
- R3: the same refusals with the document's branch there already, holding a commit of its own: every local branch is at the commit it was at.
- R4: the existing success test for `intent new` still passes, and a success test for each of `spec new`, `plan new` and `task new`, from `main`, ends on the document's branch with the file written.
- R5: the refusal tests assert status 1 for an existing document and for a commit git cannot make, and status 2 for a bad `--step`, each with its message on stderr.
