---
kind: task
step: 3
delivers: [R3, R4]
depends: [01-say-when-a-diff-fails, 02-decide-which-refs-are-judged]
size: 5
---
# Task: Have the git pre-push hook judge what git names

## What to build

Step 3 of `intent/guard-judges-what-is-pushed/plan.md`. It is a 5 because it moves the hook's logic from a shell script to a new `asdlc` hook, across reading, deciding, wording, the script and `README.md`, with tests that do real pushes.

- In `src/asdlc/io/hook.py`, read the lines git writes to a `pre-push` hook: local ref, local commit, remote ref, remote commit. A local commit of all zeros is a deletion. The local ref is a local branch when it starts with `refs/heads/`, or is `HEAD` or `@` on a branch.
- In `src/asdlc/cli.py`, add a `pre-push` entry to `_HOOKS`, and name it in the docstring of `hook run`. It lets the push through, printing nothing, where there is no repository or no `main`, or the repository does not use asdlc (`_uses_asdlc`). Otherwise it makes a record from each line (the record of task `02-decide-which-refs-are-judged`), takes the diff of the local commit with `changed_since` against `git.base`, and runs `guard` for each. It reports every branch denied and every one whose diff failed, then exits 1.
- In `src/asdlc/presentation/text.py`, word both refusals for stderr. A denial names the branch and each file with its reason. A diff that failed names what was sent, says that its changes since `main` could not be read, and says to make the branch or fetch the history first and then push as a command of its own.
- In `src/asdlc/presentation/hook.py`, the script of `git_hook` keeps its mark and its message for a missing `asdlc`, and ends with `exec asdlc hook run pre-push` in place of `asdlc branch check` and the handling of status 4.
- `README.md` says that the git hook judges what is pushed, and that one already installed has to be written again with `asdlc hook new pre-push`, after the installed `asdlc` is upgraded (the spec's C4).

An older `asdlc` on a person's `PATH` has no `pre-push` hook and exits 3, so a new script stops every push until it is upgraded.

Tests that change with the script: the two tests of the script in `tests/presentation/test_text.py`, and in `tests/test_cli.py` `test_hook_new_leaves_a_hook_it_did_not_write_unless_forced`, which looks for `asdlc branch check`. `test_the_git_hook_script_passes_on_every_status_but_4_with_no_main` tests logic that leaves the script.

## Done when

- `asdlc hook run pre-push` judges every ref git names to it, whichever branch is checked out, and exits 1 naming each branch denied and each whose diff failed.
- The script that `asdlc hook new pre-push` writes ends with `exec asdlc hook run pre-push`.
- With a real push through the installed hook, `tests/test_cli.py` shows a push from another branch and one from a detached HEAD denied for the branch sent, and a source with no merge base with `main` refused.
- With a real push through the installed hook, `tests/test_cli.py` shows a deletion and a tag push allowed from a branch the guard denies and from a detached HEAD.
- A repository that uses asdlc and has no `main` can push, and `test_the_git_hook_script_passes_on_every_status_but_4_with_no_main` is replaced by a test that the script exits with the status of `asdlc`.
- `tests/io/test_hook.py` covers the lines git writes, a deletion among them, and `tests/presentation/test_text.py` the words and the script.
- `README.md` says both things above.
