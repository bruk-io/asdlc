---
kind: task
step: 3
delivers: [R2]
depends: [02-guard-asks-first]
size: 3
---
# Task: The git pre-push hook lets a repository without asdlc push

## What to build

Step 3 of the plan. The git `pre-push` hook that `asdlc hook new` writes runs `asdlc branch check`, which task `02-guard-asks-first` makes exit 0 in a repository with a `main` that does not use asdlc, on a detached `HEAD` too. With no `main` the command still exits 4.

- In `src/asdlc/presentation/hook.py`, the script `git_hook` writes runs `asdlc branch check` without `exec` and keeps its status. It exits 0 when the status is 4 and `git rev-parse --verify --quiet` finds neither `origin/main` nor `main`. Every other status is passed on. A status of 4 with a `main` there is passed on, since 4 also means that no repository was found.
- In `README.md`, say that the guard, by either hook or by `asdlc branch check`, leaves a repository that does not use asdlc alone, what "uses asdlc" means, and that a hook file written before this change stays as it is until `asdlc hook new pre-push` is run again. A repository does not use asdlc when its `main` holds nothing under `intent/`, and no commit reached from `HEAD`, a branch or a tag holds or has held an asdlc document or a file under `.asdlc/`.
- `test_the_git_hook_runs_the_guard_and_is_recognised_as_ours` in `tests/presentation/test_text.py`, and `test_hook_new_installs_the_git_hook_and_prints_where` and `test_hook_new_leaves_a_hook_it_did_not_write_unless_forced` in `tests/test_cli.py`, look for `exec asdlc branch check`. Change those lines to the new line.

## Done when

- `tests/presentation/test_text.py` checks that the script lets status 4 through only with no `main`, and passes every other status on.
- `tests/test_cli.py` pushes through the installed hook from a repository without asdlc, and the push succeeds from a branch named `spec/<slug>`, from a detached `HEAD` and with no `main`.
- In a repository that uses asdlc, the installed hook still stops a push the guard denies.
- `README.md` says what the second item under "What to build" lists.
- `just check` exits 0.
