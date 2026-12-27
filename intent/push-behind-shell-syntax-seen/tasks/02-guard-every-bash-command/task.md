---
kind: task
step: 2
delivers: [R1, R2, R3, R4]
depends: [01-second-push-reading]
size: 3
---
# Task: Judge each folder, and start the guard for every Bash command

## What to build

Step 2 of `intent/push-behind-shell-syntax-seen/plan.md`. It uses `push_folders(command: str) -> tuple[str, ...]` in `src/asdlc/domain/shell.py`, built by task `01-second-push-reading`: every folder a line pushes from, empty when it pushes nothing.

- In `src/asdlc/cli.py`, `_guard_hook` calls `push_folders` in place of `push_folder`. For each folder in turn it does what it does now: `git.repository(call.cwd / folder)`, `git.base`, `git.documents_on`, `_uses_asdlc`, `git.current_branch`, `git.changed_since`, `guard`. A folder in no repository, in one with no main, or in one that does not use asdlc, is passed over and the next one is judged: each `return` for these today becomes a `continue`. The hook writes one JSON object at most, so it writes `push_denial` for the first folder denied and stops.
- In `plugins/asdlc/hooks/hooks.json`, the two guard handlers, with `"if": "Bash(git push*)"` and `"if": "Bash(git -C * push*)"`, become one with no `if`, with the same `command`, `timeout` and `onFailure`. The guard then starts for every Bash command. Do not change `plugins/asdlc/scripts/run-gate`.
- In `tests/test_gate.py`, add a test that the guard has one handler before Bash and that it has no `if`.
- In `tests/test_cli.py`, with `guard_hook`, add the tests in "Done when".
- In `CLAUDE.md`, the Layout section says `asdlc hook run guard` runs before Claude runs `git push` or `git -C <folder> push`. Say it runs before every Bash command and judges the lines that push.

With no `if`, text that `push_folder` takes for a push, such as a `git push` line in a multi-line commit message, is likely refused on a branch the guard denies. The spec accepts this in its C6: add no rule that drops what `push_folder` finds.

## Done when

- `_guard_hook` judges every folder `push_folders` gives, and writes one denial, for the first folder denied.
- `plugins/asdlc/hooks/hooks.json` has one guard handler, with no `if` and the same `command`, `timeout` and `onFailure` as today, and a test in `tests/test_gate.py` checks that it is the only one and has no `if`.
- Tests in `tests/test_cli.py` show a denial on a branch the guard denies for each of `(git push)`, `if true; then git push; fi`, `true & git push`, `time git push` and `env git push`.
- A test in `tests/test_cli.py` shows a denial for a line whose second push alone is denied, its first push being to a repository that does not use asdlc.
- The tests of the guard hook that are in `tests/test_cli.py` today pass unchanged.
- `CLAUDE.md` says the guard runs before every Bash command and judges the lines that push.
- `just check` exits 0.
