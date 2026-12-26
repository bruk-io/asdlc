---
kind: plan
---
# Plan: The push guard leaves a repository that does not use asdlc alone

## Files that change

- src/asdlc/domain/guard.py
- src/asdlc/io/git.py
- src/asdlc/cli.py
- src/asdlc/presentation/hook.py
- tests/domain/test_guard.py
- tests/io/test_git.py
- tests/test_cli.py
- tests/presentation/test_text.py
- README.md

## Order of work

### Step 1: Say whether a repository uses asdlc

Groundwork for steps 2 and 3. Nothing calls it yet.

- In `src/asdlc/domain/guard.py`, add `uses_asdlc(on_main, held)`. `on_main` is what `git.documents_on` gives, the files under `intent/` at main. `held` is the paths under `intent/` and `.asdlc/` that commits have held, or None when they could not be read. It is true when `on_main` is not empty, when `held` is None, or when a path in `held` starts with `.asdlc/` or is `intent/<slug>/intent.md`, `spec.md`, `plan.md`, `closed.md` or `intent/<slug>/tasks/<task>/task.md`. Any other file under `intent/` that only history holds does not count. `rule` and `guard` do not change. Say in the module's docstring that a repository that does not use asdlc is not guarded.
- A history that cannot be read counts as using asdlc, so a failed `git log` judges the push as now instead of letting it through.
- In `src/asdlc/io/git.py`, add a read of those paths: `git log` over `HEAD`, `--branches`, `--remotes` and `--tags`, with `--full-history`, `--ignore-missing` (so an unborn `HEAD` is no failure), `--diff-merges=separate` (so a file that only a merge commit adds is listed), `--root`, `--no-renames`, `-z`, `--name-only` and an empty `--format`, limited to `intent` and `.asdlc`. It gives None when git fails.

Tests: `tests/domain/test_guard.py` for `uses_asdlc`, one case for each kind of document, a file under `.asdlc/`, a file under `intent/` on main, another file under `intent/` in history only, nothing at all and None. `tests/io/test_git.py` for the read on a real repository: a document deleted since, one only on another branch, one only under a tag, one added by a merge commit, and an unborn `HEAD`.

### Step 2: The hook before `git push` and `asdlc branch check` ask first
- delivers: R1, R3

- In `src/asdlc/cli.py`, `_guard_hook` and `branch_check` ask `uses_asdlc` before they call `guard`. They read the history only when `git.documents_on(root, ref)` is empty.
- `_guard_hook` returns with no output when the answer is no. A repository with no `main` is let through as now.
- `branch_check` gives an empty listing and exits 0 when the answer is no, so it prints what a clean branch prints today, with each flag. On a detached `HEAD` with no branch named, it does that instead of the usage error. A named branch that does not exist is still status 3. A repository with no `main` still exits 4.

Tests in `tests/test_cli.py`, on a repository whose `main` has no `intent/` and whose history holds no document: the guard hook, through `guard_hook`, is silent for an unrelated file on a `spec/`, `plan/`, `tasks/`, `task/`, `change/`, `close/` and `intent/` branch, and `asdlc branch check` prints nothing, on a detached `HEAD` too. On a repository whose `main` has no `intent/` and whose `spec/<slug>` branch adds a spec and another file, the hook still refuses.

### Step 3: The git `pre-push` hook lets a repository without asdlc push
- delivers: R2

- In `src/asdlc/presentation/hook.py`, the script `git_hook` writes runs `asdlc branch check` without `exec` and keeps its status. It exits 0 when the status is 4 and `git rev-parse --verify --quiet` finds neither `origin/main` nor `main`. Every other status is passed on. A status of 4 with a `main` there is passed on, since 4 also means that no repository was found.
- In `README.md`, say that the guard, by either hook or by `asdlc branch check`, leaves a repository that does not use asdlc alone, what "uses asdlc" means, and that a hook file written before this change stays as it is until `asdlc hook new pre-push` is run again.

Tests: `tests/presentation/test_text.py` for the script. `test_the_git_hook_runs_the_guard_and_is_recognised_as_ours` there, and `test_hook_new_installs_the_git_hook_and_prints_where` and `test_hook_new_leaves_a_hook_it_did_not_write_unless_forced` in `tests/test_cli.py`, look for `exec asdlc branch check` and are changed to the new line. `tests/test_cli.py` pushes through the installed hook from a repository without asdlc: from a branch, from a detached `HEAD`, and with no `main`.

## Risks

- The riskiest step is step 2: a wrong "no" lets every push of a repository that uses asdlc through unjudged. So the history is read only when `main` holds nothing under `intent/`, and a failed read counts as using asdlc.
- The spec's design names `git log --all`, and R1 names `HEAD`, a branch or a tag. Step 1 follows R1, so a document held only by a stash or a note does not count.
- A shallow clone hides history that would have shown the repository uses asdlc, when `main` and the branch now hold nothing (C1). A repository that never committed a document or an `.asdlc/` file is let through, its first `intent/` branch included (C1).
- A push whose folder cannot be worked out is still to be refused (C2). `guard-ignores-cd` is not built yet and its plan changes `_guard_hook` too, so whichever is built second has to apply `uses_asdlc` to every push the hook judges.
- A folder named `intent/` at the root that is not asdlc's still counts (C3).
- A hook file already written by `asdlc hook new` keeps the old script. In it, a detached `HEAD` is mended by the new command, and a repository with no `main` is still refused until the hook is written again.

No step waits on an area of concern.

## Proof

- R1: `tests/domain/test_guard.py`, `uses_asdlc` is false with nothing on main and no document or `.asdlc/` file held; `tests/io/test_git.py`, the history read finds what a branch, a tag and a deleted file held; `tests/test_cli.py`, the guard hook is silent on each kind of branch in a repository without asdlc.
- R2: `tests/test_cli.py`, a push through the installed hook succeeds from a branch named `spec/<slug>`, from a detached `HEAD` and with no `main`; `tests/presentation/test_text.py`, the script lets status 4 through only with no `main`.
- R3: `tests/test_cli.py`, with nothing under `intent/` on `main`, a `spec/<slug>` branch that changes another file is still refused with the reason given today; the guard tests already in `tests/domain/test_guard.py` and `tests/test_cli.py` pass unchanged, apart from the lines that name the hook script.
- All of them: `just check` exits 0.
