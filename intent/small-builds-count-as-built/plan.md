---
kind: plan
---
# Plan: A small intent's requirements show as built once its change is merged

## Files that change

- src/asdlc/io/git.py
- src/asdlc/domain/tasks.py
- src/asdlc/domain/requirements.py
- src/asdlc/cli.py
- README.md
- tests/io/test_git.py
- tests/domain/test_tasks.py
- tests/domain/test_requirements.py
- tests/test_cli.py

## Order of work

### Step 1: Read each merge's subject with its files

Groundwork for steps 2 and 5. In `src/asdlc/io/git.py`, add `merges(root, ref)`: for each merge commit on the ref's first-parent line, a pair of its subject and the files it brought in or removed. It asks git once, with the flags `merged_files` uses (`--diff-merges=first-parent`, `--no-renames`, `--name-only`, `core.quotePath=false`) and the subject in the format. `merge_subjects` and `merged_files` stay as they are for their present callers.

Test it in `tests/io/test_git.py` on a real repository: a merge that brought one file under `intent/` and one outside it gives its subject and both.

### Step 2: Decide which intents have a merged change
- delivers: R2, R3

In `src/asdlc/domain/tasks.py`, add `changed_intents(merges, folder="intent/")`. It takes the pairs from step 1 and returns the slugs of the intents whose change is merged: the subject is one `merged_branches` reads as `change/<slug>`, and at least one of the merge's files does not start with `folder`. A merge with only documents, or with no file, does not count. Only merges count, so a branch that exists, or a pull request that is open or closed without a merge, adds nothing.

Test it in `tests/domain/test_tasks.py` on plain data: both subject forms `merged_branches` reads, a merge of the plan alone, a merge of the plan and code, a `task/` merge, and no merges.

### Step 3: Give a small intent's requirements as built
- delivers: R1, R5

In `src/asdlc/domain/requirements.py`, `requirements` takes `changed: frozenset[str] = frozenset()` after `done`. `_progress` gives `built` when the requirement's intent is in `changed` and has no task file at all. An intent with one task or more is worked out as now, including a requirement of it that no task delivers. `lint.py` calls `requirements(documents)` and needs no change.

Test it in `tests/domain/test_requirements.py`: a merged small intent, the same intent with no merge, and an intent with a task, where neither the delivered requirement nor an undelivered one changes.

### Step 4: List a small intent with a merged change at the stage built
- delivers: R4, R5

In `src/asdlc/domain/tasks.py`, `intents` takes `changed: frozenset[str] = frozenset()` and hands `_stage` whether the intent is in it. `_stage` keeps its order: `closed` first, then the two answers for an intent with tasks, then `built` for a changed intent with none, then `plan`, `spec` and `intent`.

Test it in `tests/domain/test_tasks.py`: a small intent that is changed reads `built`, a closed one reads `closed`, and one with tasks has the stage it had.

### Step 5: Read the merges in the command and say so in the README
- delivers: R1, R3, R4

In `src/asdlc/cli.py`, add `_changed(options)`: it takes the repository and main from `_main`, reads `git.merges`, and calls `changed_intents`. With no repository that has a main it returns an empty set. For a `--root` below the top of its repository, the folder it passes is that root's `intent/`, worked out with `files.inside` as `_remote_library` does. Hand the result to `requirements` in `_requirements` (which `requirement list` and `requirement show` use) and to `intents` in `intent_list` and `intent_show`.

In `README.md`, where it says a requirement is built when every task that delivers it is done, add that an intent with no task has its requirements and its stage read as built once `change/<slug>` is merged into `main` with at least one file outside `intent/`, by a merge commit.

Test it in `tests/test_cli.py` on a real repository with a small intent: while `change/<slug>` is unmerged, `requirement list` gives `planned`; after a `--no-ff` merge of it with a code file, `requirement list` and `requirement show` give `built`, and `intent list` and `intent show` give `built`.

## Risks

- C1: a merged change is taken at its word, so one that built only part of its spec lists every requirement as built, as does a requirement added after the merge. The concern records the decision to accept this; the build does not try to measure what was built.
- C2: R4 changes what `intent list` shows as well as the requirements. The concern records the decision to keep it.
- A squash or rebase merge of a change is not seen, as for tasks.
- The riskiest step is 3: a test of "no task delivers this requirement" in place of "the intent has no task" would mark requirements of an intent with tasks as built, against R5.
- `.claude/workflows/asdlc-loop.js` skips an intent at `plan` with a merged `change/<slug>` pull request. Such an intent will now read `built`, for which the workflow starts no document, so it needs no change here.

## Proof

- R1: the tests of step 3 in `tests/domain/test_requirements.py` and of step 5 in `tests/test_cli.py`. In this repository, `uv run asdlc requirement list` gives `built` for `remote-session-task-start.R1` to `R8` (PR #114 merged that change with code and tests).
- R2: the test of a merge of the plan alone in `tests/domain/test_tasks.py`.
- R3: the test with no merges in `tests/domain/test_tasks.py`, and the unmerged branch in the `tests/test_cli.py` test.
- R4: the tests of step 4 in `tests/domain/test_tasks.py` and the `intent list` and `intent show` checks in `tests/test_cli.py`. In this repository, `uv run asdlc intent list` gives `built` for `remote-session-task-start`.
- R5: the tests of an intent with tasks in `tests/domain/test_requirements.py` and `tests/domain/test_tasks.py`.
- All: `just check` passes.
