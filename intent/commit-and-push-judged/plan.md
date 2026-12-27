---
kind: plan
---
# Plan: A commit made in the same command as a push is never judged

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/domain/guard.py
- src/asdlc/presentation/hook.py
- src/asdlc/cli.py
- tests/domain/test_shell.py
- tests/domain/test_guard.py
- tests/presentation/test_hook.py
- tests/test_cli.py

## Order of work

### Step 1: Read a line for a commit that comes before a push

Groundwork for step 2, and the riskiest step. In `src/asdlc/domain/shell.py`, add a function that gives, for each push on a line that has a command that can make a commit before it, the folder of the push and the folder of each such command, each folder with whether it can be worked out. It gives nothing for every other line, and it never raises. A push is `git`, git's options, then `push`.

The commands that can make a commit are the ones R4 names: `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull` and `commit-tree`, and `git subtree` with `add`, `merge`, `pull` or `split`. They are matched by name, whether or not the run would make a commit. Two forms do not count: `git pull --ff-only` with no other word after `pull` than `-q` or `--quiet`, and `git merge`, `rebase`, `cherry-pick`, `revert` or `am` with `--abort` or `--quit` and no other word.

The function gives commands in order and follows `cd` and `git -C` as `parts` does, and sees past `( )`, `then`, `env` and `time`. `parts` as it stands cannot be used unchanged:

- It reads `echo '$(git commit)' && git push`, `echo ';' git commit x && git push` and `a=(git commit) && git push` as having a commit, and none of them has one (R4).
- It splits `git -C $(pwd) commit -m x && git push` at the parentheses and finds no commit (R1).

So a quoted or escaped operator is a word, a `$(...)` that is single-quoted or backslashed is not read, the words of an array assignment are not a command, and a `$(...)` stays part of the word it is written in while the command inside it is still read. `parts` answers as it does today, because the merge gate reads it. Step 1 of `intent/push-behind-shell-syntax-seen/plan.md` adds a reading with most of these differences, which does not follow `cd`. If it is on `main` when this step is built, share its splitting and do not write a second one.

A folder cannot be worked out when it is written with `$` or a backquote, when it is `cd -`, and after `pushd` or `popd`. A relative folder after such a one cannot be either, and a later absolute path can. A `cd` with no folder goes to `~`. These are the cases of `guard-ignores-cd.R4`, apart from a folder that is not there, which step 2 checks. If `guard-ignores-cd` is built first, use its reading of them.

Tests in `tests/domain/test_shell.py`: each command and each `git subtree` form before a push; the two forms left out, and `git pull --ff-only origin x` and `git merge --ff-only x`, which count; `git commit` after the push, and in a comment, a quoted message and a here-document body; the four lines above; and each folder that cannot be worked out.

### Step 2: Refuse the line, and say how to push
- delivers: R1, R2, R3, R4

First, in a Claude Code session that has the plugin, try whether the guard starts on `git commit -m x && git push` on a branch the guard denies, and write what happened in the pull request. The `if` filters in `plugins/asdlc/hooks/hooks.json` are `Bash(git push*)` and `Bash(git -C * push*)`, and the spec did not try this. If it does not start and those filters are still there, stop: the spec's design leaves that file unchanged, so it has to be revised first.

- In `src/asdlc/domain/guard.py`, add a pure function that says whether such a push is refused. When the push's folder cannot be worked out, it is. Otherwise it is when the pushed repository uses asdlc and a commit command runs in that same repository or in a folder that cannot be worked out. No file is judged.
- In `src/asdlc/presentation/hook.py`, add a function that gives the deny JSON, as `push_denial` does: commit first, then run `git push` as a command of its own, and as `git -C <absolute path> push` when the folder could not be worked out (R2). The words do not claim that a commit was made.
- In `src/asdlc/cli.py`, `_guard_hook` asks step 1's function first, before it returns for a line in which today's reading finds no push. A folder that is not there as the hook runs cannot be worked out. A known push folder that is in no repository is not refused. Whether the pushed repository uses asdlc is asked with `_uses_asdlc`, with no files on main when `git.base` gives none, so that its history is still read. Two folders are the same repository when `git.repository` gives the same answer for both. The hook writes one JSON object at most. When nothing is refused here, the rest of `_guard_hook` runs as it does without this work (R3, R4).

Tests: `tests/domain/test_guard.py` for the decision, `tests/presentation/test_hook.py` for the words, and `tests/test_cli.py` with `guard_hook` for a refused `git add -A && git commit -m x && git push`, the same line in a repository that does not use asdlc, and a commit in one checkout followed by a push of another.

## Risks

- A reading that takes text for a command refuses a line that pushes without committing (R4), and one that misses a command lets a commit go up unjudged (R1). This is why step 1 is the riskiest.
- The spec's design says the function reads with `parts`. Step 1 departs from that where `parts` would break R1 or R4, and leaves `parts` itself alone.
- Refusing by name stops lines whose commit would have been allowed, such as `git commit -m x && git push` (C1).
- `git switch`, `checkout`, `reset` and `branch -f` before a push are not refused (C2).
- A line whose push folder cannot be worked out is refused even for a repository without asdlc (C3).
- A script, an alias, a function, `bash -c`, a body fed to a shell, a loop, or a push from another worktree can still send a commit unjudged, and the guard may not start for a line in parentheses (C4). `cd` in a pipeline or a background job is followed as `parts` follows it, so a commit or a push there can be placed in the wrong folder.
- `git -C "$DIR" push` on its own is refused once `guard-ignores-cd` is built (C5). This work does not change that.
- The order with the other open work matters (C6). `push-behind-shell-syntax-seen` is not fully built and changes `shell.py` and `_guard_hook`; `guard-ignores-cd` and `guard-judges-what-is-pushed` are not built and change the guard too. Whichever is built later reads the others' work.

## Proof

- R1: `tests/domain/test_shell.py`, each commit command before a push is found; `tests/domain/test_guard.py`, the refusal in a repository that uses asdlc and for a folder that is not known; `tests/test_cli.py`, `git add -A && git commit -m x && git push` is denied.
- R2: `tests/presentation/test_hook.py`, the reason asks for the commit first and `git push` on its own, and for `git -C <absolute path> push` when the folder is not known.
- R3: `tests/domain/test_shell.py`, the function gives nothing for a push on its own; the tests of the guard hook in `tests/test_cli.py` pass unchanged.
- R4: `tests/domain/test_shell.py`, the function gives nothing for the two forms left out, for `git commit` after the push, and for text that only looks like a commit command; the tests of the guard hook pass unchanged.
- All of them: `just check` exits 0.
