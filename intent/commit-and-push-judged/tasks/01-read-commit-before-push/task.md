---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Read a line for a commit that comes before a push

## What to build

Step 1 of `intent/commit-and-push-judged/plan.md`, groundwork for step 2. In `src/asdlc/domain/shell.py`, add a pure function that takes a command line and gives, for each push on a line that has a command that can make a commit before it, the folder of the push and the folder of each such command, each folder with whether it can be worked out. It gives nothing for every other line, and it never raises. A push is `git`, git's options, then `push`. Nothing calls it yet, so the guard behaves as before.

The commands that can make a commit are `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull` and `commit-tree`, and `git subtree` with `add`, `merge`, `pull` or `split`. They are matched by name, whether or not the run would make a commit. Two forms do not count: `git pull --ff-only` with no other word after `pull` than `-q` or `--quiet`, and `git merge`, `rebase`, `cherry-pick`, `revert` or `am` with `--abort` or `--quit` and no other word.

The function gives commands in order, follows `cd` and `git -C` as `parts` does, and sees past `( )`, `then`, `env` and `time`. `parts` as it stands cannot be used unchanged:

- It reads `echo '$(git commit)' && git push`, `echo ';' git commit x && git push` and `a=(git commit) && git push` as having a commit, and none of them has one (R4 of `spec.md`).
- It splits `git -C $(pwd) commit -m x && git push` at the parentheses and finds no commit (R1).

So a quoted or escaped operator is a word, a `$(...)` that is single-quoted or backslashed is not read, the words of an array assignment are not a command, and a `$(...)` stays part of the word it is written in while the command inside it is still read. `parts` and `push_folder` answer as they do today, because the merge gate and the guard read them.

Step 1 of `intent/push-behind-shell-syntax-seen/plan.md` adds a reading with most of these differences, which does not follow `cd`. If it is on `main` when this task is built, share its splitting and do not write a second one.

A folder cannot be worked out when it is written with `$` or a backquote, when it is `cd -`, and after `pushd` or `popd`. A relative folder after such a one cannot be either, and a later absolute path can. A `cd` with no folder goes to `~`. These are the cases of `guard-ignores-cd.R4`, apart from a folder that is not there, which the task for step 2 checks. If `guard-ignores-cd` is built first, use its reading of them.

This is a 5 because it has several moving parts (quoting, substitutions, array assignments, here-documents, folders), and a mistake either way breaks a requirement: text taken for a command refuses a line that does not commit (R4), and a missed command lets a commit go up unjudged (R1).

## Done when

- `tests/domain/test_shell.py` shows each commit command and each `git subtree` form before a push being found.
- Tests show that `git pull --ff-only` and `git merge --abort` before a push give nothing, and that `git pull --ff-only origin x` and `git merge --ff-only x` count.
- Tests show that nothing is given for a push on its own, and for `git commit` after the push, in a comment, in a quoted message and in a here-document body.
- Tests cover the four lines above: the first three give nothing, and `git -C $(pwd) commit -m x && git push` finds the commit.
- A test covers each case of a folder that cannot be worked out.
- What `parts` and `push_folder` answer is unchanged, and their tests pass unchanged.
- `just check` exits 0.
