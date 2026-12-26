---
kind: task
step: 1
delivers: [R1, R2, R3, R4, R5]
size: 5
---
# Task: Refuse a task start whose switch could not create a file, and put the checkout back

## What to build

On macOS `asdlc task start` stops with `UnicodeDecodeError` when main holds a file whose name is not UTF-8: git says it cannot create the file, the message holds the name's bytes, and `_git` in `src/asdlc/io/git.py` reads it strictly. This task is step 1 of `intent/task-start-crashes-on-non-utf8-names/plan.md`; its requirements R1 to R5 are in `spec.md` beside it. It is a 5 because it has several moving parts in three layers and a test setup that relies on git's behaviour and has not been tried on Linux, where CI runs. It is not split: reading git's message leniently and refusing on it have to land together, since with the first alone a start exits 0, pushes its claim and leaves a file deleted.

In `src/asdlc/io/git.py`, `switch`, `switch_new`, `switch_at` and `switch_from_remote` return a `Ran` (the class is in that file): `ok` is whether git exited 0, `err` is its stderr decoded with replacement, and `out` is empty. They run git with `LC_ALL=C` added to the environment, because the words matched below are translated in other locales. `switch_back` returns `bool` as now, from `switch(...).ok`; its `git switch --detach` call also decodes with replacement. The later calls for the upstream (`branch --set-upstream-to`, `branch --unset-upstream`) stay as they are, and `_git` stays strict for everything else.

In `src/asdlc/domain/build.py`, add `uncreated(said: str) -> bool`: true when `said` holds `unable to create file` or `unable to create symlink`.

In `src/asdlc/cli.py`:

- `_on_branch` tests `git.switch(root, branch).ok`, and prints git's stderr before its refusal.
- `_carry_out` and `_carry_on` ask `build.uncreated` right after the switch, whatever git exited with, and before `commit_empty`, `_as_draft`, any push or any pull request. When it is true, or git exited non-zero, they print git's message on stderr and raise. The reason for the first says that git could not create a file.
- `task_start` notes `was`, the commit of a local task branch that was there before, for a `build.Resume` with `reuse` as well as for a `build.Start`, so `_put_back` returns the branch there.

In `tests/conftest.py`, add a helper that gets a name git cannot create onto the remote's `main` or onto a task's branch:

1. Commit `api/keep` to `main` and bring it into the `remote` clone, so `api/` is a folder in its checkout.
2. In a clone from `second_clone`, put a file named `api/caf` + byte `E9` + `.py` in the index with `git update-index -z --index-info` (mode `100644`, or `120000` for a symbolic link), with no file on disk, then commit and push.
3. Make `api/` in the `remote` clone mode `0o500`, and make it writable again when the test ends. Skip when run as root, as `locked` does.

The plan records that on macOS with git 2.56.0 git then says `error: unable to create file api/caf<E9>.py: Permission denied` and `git switch` exits 0, for a file and for a symbolic link, and that switching back left nothing uncommitted. It was not tried on Linux (`ubuntu-24.04` in CI). If git there words or orders it differently, the helper is what changes.

Tests:

- `tests/domain/test_build.py`: `uncreated` for each of the two phrases, for a `fatal: cannot create directory at` message and for empty stderr.
- `tests/io/test_git.py`: change the assertions on the four functions to `.ok`; a switch that leaves the bad name out returns `ok` true with the replacement character in `err`; a `post-checkout` hook that prints `$LC_ALL` to stderr shows `C`.
- `tests/test_task_start.py`: the cases under "Done when". `everything` in that file gives what to compare before and after, and `ran_without_traceback` is in `tests/conftest.py`.

Out of this task: the merge of a resume (step 2), and the commands that make a document, which reach `git.switch` through `_on_branch` and are not refused when a switch exits 0 with a file left out. The spec covers `task start` alone.

## Done when

- A start, a `--resume` with no local branch and a `--resume` with a local branch behind the remote's each pass `ran_without_traceback` and exit 1 on the bad name, and so does a case where the bad bytes are a folder's name, which git refuses with exit 128.
- In each of those, stderr holds git's words and `api/caf`, the replacement character, `.py` (for the folder case, the folder's name as git printed it, with the replacement character).
- A start and a `--resume` are refused for a file and for a symbolic link though git exits 0, and the pull request list and the remote's branches are as before.
- `everything(remote, gh)` is equal before and after, and the checkout is on the branch or commit it was on with nothing uncommitted, for: a start with no local branch, a start that reuses a stale leftover branch, a `--resume` with no local branch and a `--resume` with a local branch behind the remote's.
- A start succeeds when a `post-checkout` hook writes, changes and removes a file, and when a submodule is left at another commit.
- The tests of `uncreated` and of the four switch functions described above are there.
- `just check` passes.
