---
kind: task
step: 2
delivers: [R1, R2, R3, R4]
depends: [01-read-commit-before-push]
size: 3
---
# Task: Refuse a line that commits before it pushes, and say how to push

## What to build

Step 2 of `intent/commit-and-push-judged/plan.md`, using the function task `01-read-commit-before-push` adds to `src/asdlc/domain/shell.py`.

First, in a Claude Code session that has the plugin, try whether the guard starts on `git commit -m x && git push` on a branch the guard denies, and write what happened in the pull request. The `if` filters in `plugins/asdlc/hooks/hooks.json` are `Bash(git push*)` and `Bash(git -C * push*)`, and the spec did not try this. If it does not start and those filters are still there, stop: the spec's design leaves that file unchanged, so it has to be revised first.

- In `src/asdlc/domain/guard.py`, add a pure function that says whether such a push is refused. When the push's folder cannot be worked out, it is. Otherwise it is when the pushed repository uses asdlc and a commit command runs in that same repository or in a folder that cannot be worked out. No file is judged.
- In `src/asdlc/presentation/hook.py`, add a function that gives the deny JSON, as `push_denial` does: commit first, then run `git push` as a command of its own, and as `git -C <absolute path> push` when the folder could not be worked out. The words do not claim that a commit was made.
- In `src/asdlc/cli.py`, `_guard_hook` asks the new reading first, before it returns for a line in which `push_folder` finds no push. A folder that is not there as the hook runs cannot be worked out. A known push folder that is in no repository is not refused. Whether the pushed repository uses asdlc is asked with `_uses_asdlc`, with no files on main when `git.base` gives none, so that its history is still read. Two folders are the same repository when `git.repository` gives the same answer for both. The hook writes one JSON object at most. When nothing is refused here, the rest of `_guard_hook` runs as it does without this work.

`guard-ignores-cd`, `guard-judges-what-is-pushed` and `push-behind-shell-syntax-seen` change the guard too. Read what of theirs is on `main` when building.

## Done when

- The pull request says what happened when `git commit -m x && git push` was tried in a Claude Code session with the plugin.
- `tests/domain/test_guard.py` covers the refusal in a repository that uses asdlc and for a push folder that cannot be worked out, and no refusal in a repository that does not use asdlc or for a commit in another repository.
- `tests/presentation/test_hook.py` shows the reason asks for the commit first and `git push` on its own, and for `git -C <absolute path> push` when the folder is not known.
- `tests/test_cli.py`, with `guard_hook`, shows `git add -A && git commit -m x && git push` denied, the same line allowed in a repository that does not use asdlc, and a commit in one checkout followed by a push of another not refused.
- The tests of the guard hook that were already there pass unchanged.
- `plugins/asdlc/hooks/hooks.json` is not changed.
- `just check` exits 0.
