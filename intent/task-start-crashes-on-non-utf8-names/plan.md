---
kind: plan
---
# Plan: Starting a task crashes on a file name that is not UTF-8

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/build.py
- src/asdlc/cli.py
- tests/conftest.py
- tests/io/test_git.py
- tests/domain/test_build.py
- tests/test_task_start.py
- README.md

## Order of work

### Step 1: a switch that leaves a file out is refused and put back
- delivers: R1, R2, R3, R4, R5

Reading git's message leniently and refusing on it land together. With the first alone, a start would exit 0, push its claim and leave a file deleted.

In `src/asdlc/io/git.py`, `switch`, `switch_new`, `switch_at` and `switch_from_remote` return a `Ran` (the class is in that file): `ok` is whether git exited 0, `err` is its stderr decoded with replacement, and `out` is empty. They run git with `LC_ALL=C` added to the environment, because the words matched below are translated in other locales. `switch_back` returns `bool` as now, from `switch(...).ok`; its `git switch --detach` call also decodes with replacement, so that putting a checkout back cannot raise on the same bytes. The later calls that are for the upstream (`branch --set-upstream-to`, `branch --unset-upstream`) stay as they are, and `_git` stays strict for everything else.

In `src/asdlc/domain/build.py`, add `uncreated(said: str) -> bool`: true when `said` holds `unable to create file` or `unable to create symlink`.

In `src/asdlc/cli.py`:

- `_on_branch` tests `git.switch(root, branch).ok`, and prints git's stderr before its refusal.
- `_carry_out` and `_carry_on` ask `build.uncreated` right after the switch, whatever git exited with, and before `commit_empty`, `_as_draft`, any push or any pull request. When it is true, or git exited non-zero, they print git's message on stderr and raise. The reason for the first says that git could not create a file.
- `task_start` notes `was`, the commit of a local task branch that was there before, for a `build.Resume` with `reuse` as well as for a `build.Start`, so `_put_back` returns the branch there.

In `tests/conftest.py`, add a helper that gets a name git cannot create onto the remote's `main` or onto a task's branch, on any file system a test runs on:

1. Commit `api/keep` to `main` and bring it into the `remote` clone, so `api/` is a folder in its checkout.
2. In a clone of the origin of its own, since a test that has started the task holds the folder `second_clone` uses, put a file named `api/caf` + byte `E9` + `.py` in the index with `git update-index -z --index-info` (mode `100644`, or `120000` for a symbolic link), with no file on disk, then commit and push.
3. Make `api/` in the `remote` clone mode `0o500`, and make it writable again when the test ends. Skip when run as root, as `locked` does.

git then says `error: unable to create file api/caf<E9>.py: Permission denied`, with the byte as it is, and `git switch` exits 0. This was tried on macOS with git 2.56.0, for a file and for a symbolic link, and `git switch` back then left nothing uncommitted. It was not tried on Linux, where CI runs (`ubuntu-24.04`).

Tests:

- `tests/domain/test_build.py`: `uncreated` for each of the two phrases, for a `fatal: cannot create directory at` message and for empty stderr.
- `tests/io/test_git.py`: change the assertions on the four functions to `.ok`; a switch that leaves the bad name out returns `ok` true with the replacement character in `err`; a `post-checkout` hook that prints `$LC_ALL` to stderr shows `C`.
- `tests/test_task_start.py`: the cases under Proof for R1 to R5.

### Step 2: the merge of a resume that cannot create a file
- delivers: R2, R6

In `src/asdlc/io/git.py`, `merge` returns a `Ran` in the same way and runs with `LC_ALL=C`.

In `src/asdlc/cli.py`:

- `_merge_in` tests `git.merge(root, ref).ok`, and prints git's stderr before its refusal that git would not merge.
- `_carry_on` also returns whether the merge was stopped by a file git could not create: it exited non-zero, `git.merging(root)` is false and `build.uncreated` is true of its stderr. It prints git's message and does not raise, so the caller puts the checkout back and then reports.
- When the merge fails for another reason and leaves no merge in progress, `_carry_on` prints git's message and raises as now, and the reason no longer gives an unset committer as its only cause.
- `task_start`, on a stopped merge, calls `_put_back` as for any failure (outside the `try`, so it runs once), then reads `git.uncommitted` and fails with the reason below.
- `_put_back` moves the branch only when it is not at `commit` already. A merge that failed moved no branch, and when `switch_back` could not leave the task's branch, `git branch --force` on a checked-out branch fails and would warn that the branch could not be put back.
- The docstring of `task_start`, which is its help, says what a `--resume` whose merge cannot create a file leaves.

In `src/asdlc/domain/build.py`, add a function that takes the branch and the uncommitted paths and returns the reason: that git could not create a file as it merged, that the pull request is left a draft, and each path left uncommitted. When `git.uncommitted` could not answer, the reason says that and what git said. `_put_back` already says when it could not put the checkout back.

In `README.md`, in the paragraph on `asdlc task start --resume`, add one sentence: a resume whose merge cannot create a file is refused, and can leave files uncommitted.

Tests:

- `tests/domain/test_build.py`: the reason with no path, with several and with an unreadable status.
- `tests/io/test_git.py`: change the assertions on `merge` to `.ok`; a merge given the bad name is not ok, leaves no merge in progress and has the replacement character in `err`.
- `tests/test_task_start.py`: the cases under Proof for R6.

## Risks

- The riskiest step is step 2. It is the one path that leaves a person's checkout changed (C1): the command removes nothing, so what it prints is all the person has to go on. A later `--resume` is refused while those files are uncommitted.
- The refusal matches git's English words. A git that words the message differently would let a switch with a missing file through. `LC_ALL=C` covers translation, and the tests run real git, so a change of wording fails them.
- A `post-checkout` hook writes to the same stderr. One that prints either phrase would refuse a start that created every file.
- The commands that make a document (`asdlc plan new` and the others) reach `git.switch` through `_on_branch`. After step 1, a switch there that exits 0 with a file left out no longer crashes and is not refused, so the command goes on. The spec covers `task start` alone.
- The test setup relies on a folder's mode. A test run as root is skipped, and it has not been tried on Linux. If git there words or orders it differently, the helper is what changes.

## Proof

All in `tests/test_task_start.py` unless named, each with the helper in `tests/conftest.py`. `just check` runs them.

- R1: a start, a `--resume` with no local branch and a `--resume` with a local branch behind the remote's each pass `ran_without_traceback` and exit 1. So does one where the bad bytes are a folder's name, which git refuses with exit 128.
- R2: in each of those, and in the merge case under R6, stderr holds git's words and `api/caf`, the replacement character, `.py`.
- R3: a start and a `--resume` are refused for a file and for a symbolic link, though git exits 0. The pull request list and the remote's branches are as before.
- R4: with `everything(remote, gh)` equal before and after, and the checkout on the branch or commit it was on with nothing uncommitted: a start with no local branch, a start that reuses a stale leftover branch, a `--resume` with no local branch and a `--resume` with a local branch behind the remote's.
- R5: a start succeeds when a `post-checkout` hook writes, changes and removes a file, and when a submodule is left at another commit.
- R6: a `--resume` with a commit on each side, where the remote's branch brings in the bad name and one other new file, exits 1, leaves the local branch at its commit, the remote's branch unchanged, no merge in progress and the pull request a draft, and stderr names the new file and says the draft is left. The checkout is back where it was. It is run once from a pull request that was ready and once from a branch with none. A further case, where `main` tracks the new file with other content, stays on the task's branch, and stderr says the checkout could not be put back and has no warning about the branch.
