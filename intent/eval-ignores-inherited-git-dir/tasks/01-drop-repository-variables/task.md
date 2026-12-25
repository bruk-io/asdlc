---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 3
---
# Task: Run an eval copy's git commands without the repository's variables

## What to build

This is Step 1 of `intent/eval-ignores-inherited-git-dir/plan.md`, all of it. It delivers R1 to R4 of that intent's spec.

In `src/asdlc/io/evals.py`, add a function that gives the environment git is run with: a copy of `os.environ` that leaves out every name `git rev-parse --local-env-vars` prints. Ask git for the names; do not write the list into the code. They can be asked once and kept, with `functools.cache` on the function that asks, while the environment is copied anew at each call. `os.environ` itself is not changed.

Give that environment as `env=` to both places in the file that start git, `_git` and `file_bytes`. That covers `make_copy` (its `init`, `fetch`, `checkout`, `add` and `commit` in the copy, and its `ls-files` in the person's repository), `ignores`, `ignored` and `file_bytes`. `run`, `src/asdlc/io/git.py`, `src/asdlc/cli.py` and `domain` do not change: the spec's C1 keeps the git commands outside the copy out of this intent.

In `tests/io/test_eval_runs.py`, add one test on the `repository` fixture of `tests/conftest.py`, parametrized over `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` and `GIT_COMMON_DIR`, and over a clean index and one with a change to a file staged.

- Set each variable to its absolute path in that repository: `.git` for `GIT_DIR` and `GIT_COMMON_DIR`, the repository's folder for `GIT_WORK_TREE`, `.git/index` and `.git/objects` for the other two.
- Commit a `CLAUDE.md` first, so that the copy has today's configuration to take.
- Make one copy with the variable unset and one with it set, each in its own folder from `evals.new_folder()`, both at the commit `git.commit_at(repository, "main")` gives.
- Set the variable inside `monkeypatch.context()` around the `make_copy` call alone. The `git` helper in `tests/conftest.py` inherits the environment and would follow it too, so a call made while it is set could read the wrong thing and pass for the wrong reason.
- Before and after that call, record the person's branches (`for-each-ref`), index (`ls-files -s`), work tree (`evals.manifest`) and the files under `.git/objects`.

Run the test before changing `evals.py` and see it fail.

Two things to know while building:

- The names git prints include `GIT_CONFIG_PARAMETERS` and `GIT_CONFIG_COUNT`, so the git commands of a copy stop seeing settings given through them. The spec's C2 accepts this.
- `_no_background_git` in `tests/conftest.py` turns off background maintenance through `GIT_CONFIG_COUNT`, so it no longer reaches the git commands of a copy. A commit in a copy may then start maintenance in the background.

The accepted spec of `interrupted-eval-run-recorded` also changes how `_git` and `file_bytes` start git. If that is on `main` when this is built, keep its change in both places.

## Done when

- With each of the five variables set, from a clean index and with a change staged, the person's branches, index and work tree after `make_copy` equal what they were before it (R1).
- With `GIT_DIR` set, `make_copy` returns true, the copy has a `.git` folder of its own, `git remote` in it prints nothing, and `HEAD~1` is the starting commit with nothing after `HEAD` (R2).
- With each of `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` and `GIT_COMMON_DIR` set, `make_copy` returns true and the copy's `HEAD^{tree}`, `HEAD~1`, `evals.manifest` and remotes equal those of the copy made with the variable unset, all read with the variable unset (R3).
- With `GIT_OBJECT_DIRECTORY` or `GIT_COMMON_DIR` set, the files under the person's `.git/objects` after `make_copy` are the same as before it (R4).
- Both places in `src/asdlc/io/evals.py` that start git pass the environment, and no list of variable names is written into the code.
- `just check` exits 0.
