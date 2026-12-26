---
kind: task
step: 1
delivers: []
size: 3
---
# Task: Say whether a repository uses asdlc

## What to build

Step 1 of the plan: groundwork for the two tasks after it. Nothing calls it yet. The plugin's hook before `git push` runs in every repository, and the guard judges a repository that does not use asdlc against documents that are not there.

- In `src/asdlc/domain/guard.py`, add `uses_asdlc(on_main, held)`. `on_main` is what `git.documents_on` in `src/asdlc/io/git.py` gives, the files under `intent/` at main. `held` is the paths under `intent/` and `.asdlc/` that commits have held, or None when they could not be read. It is true when `on_main` is not empty, when `held` is None, or when a path in `held` starts with `.asdlc/` or is `intent/<slug>/intent.md`, `spec.md`, `plan.md`, `closed.md` or `intent/<slug>/tasks/<task>/task.md`. Any other file under `intent/` that only history holds does not count.
- `rule` and `guard` do not change. Say in the module's docstring that a repository that does not use asdlc is not guarded.
- A history that cannot be read counts as using asdlc, so a failed `git log` judges the push as now instead of letting it through.
- In `src/asdlc/io/git.py`, add a read of those paths: `git log` over `HEAD`, `--branches`, `--remotes` and `--tags`, with `--full-history`, `--ignore-missing` (so an unborn `HEAD` is no failure), `--diff-merges=separate` (so a file that only a merge commit adds is listed), `--root`, `--no-renames`, `-z`, `--name-only` and an empty `--format`, limited to `intent` and `.asdlc`. It gives None when git fails. It does not use `--all`, which the spec's design names: R1 names `HEAD`, a branch or a tag, so a document held only by a stash or a note does not count.

`io` and `domain` import nothing from each other.

## Done when

- `tests/domain/test_guard.py` has a case of `uses_asdlc` for each kind of document, a file under `.asdlc/`, a file under `intent/` on main, another file under `intent/` in history only (false), nothing at all (false) and None (true).
- `tests/io/test_git.py` checks the read on a real repository for a document deleted since, one only on another branch, one only under a tag, one added by a merge commit, and an unborn `HEAD`.
- `rule` and `guard` are unchanged, and the module's docstring says a repository that does not use asdlc is not guarded.
- `just check` exits 0.
