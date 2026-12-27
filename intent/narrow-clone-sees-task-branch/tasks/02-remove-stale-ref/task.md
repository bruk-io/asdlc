---
kind: task
step: 2
delivers: [R7]
depends: [01-ask-about-branch]
size: 3
---
# Task: Remove a task's ref that the remote no longer has

## What to build

Step 2 of `intent/narrow-clone-sees-task-branch/plan.md`, delivering R7 of the spec beside it. A ref for a branch that the clone's fetch settings do not cover, brought in by itself, is not removed by the pruning fetch when the branch is deleted on the remote, and `asdlc task list` would go on reading the task as claimed. That a pruning fetch leaves such a ref is expected and has not been tried: the tests settle it.

It uses `remote_heads`, `drop_remote_ref` and `fetch_refspecs` in `src/asdlc/io/git.py`, which the task `01-ask-about-branch` adds.

In `src/asdlc/domain/build.py`, add a pure function that takes the branches under `refs/remotes/origin/` and the clone's fetch refspecs, and gives the `task/` branches that no refspec covers. A refspec covers a branch when the part before its `:`, less any `+`, is `refs/heads/<branch>` or `<branch>`, or is a pattern with `*` that matches one of them, and its other side puts it at `refs/remotes/origin/<branch>`. A negative refspec, one that starts with `^`, takes back what it matches.

In `src/asdlc/cli.py`:

- `_fetched` starts one deadline, `git.FETCH_LIMIT` seconds, before `git.fetch`, and gives that deadline back for the task `03-bring-branch-in` to use.
- After a fetch that worked, it takes the uncovered branches, asks `git.remote_heads` about them with the time left, and calls `git.drop_remote_ref` for each one the remote does not have.
- When the remote gives no answer it removes nothing, and treats that as a failed fetch, as building-a-task.R10 says: `task list` and `task show` warn and go on, `task start` and `task stop` exit 1.
- A clone that fetches every branch has no uncovered branch, so it asks the remote nothing more.
- `_after_losing`, which fetches again after a lost claim, does the same removal after a fetch that worked.

Other commands than the `task` ones also call `_fetched` (`_measures` and `eval_new`), so they get the removal too.

## Done when

- A pure function in `src/asdlc/domain/build.py` gives the `task/` branches that no fetch refspec covers.
- Tests in `tests/domain/test_build.py` cover it with the refspec of a full clone (nothing is uncovered), of a single-branch clone, with a pattern that covers some tasks, with a negative one, and with a branch that is not a task's.
- A test in `tests/test_cli.py`, in a `--single-branch` clone where a task's ref was brought in with `git.fetch_branch` and the branch then deleted on the remote, shows `task list` and `task show` giving the state they give in a clone that never had the ref.
- When `git.remote_heads` gives no answer, no ref is removed and the command does what it does for a failed fetch.
- `just check` exits 0.
