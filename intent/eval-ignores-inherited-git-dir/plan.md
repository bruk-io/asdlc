---
kind: plan
---
# Plan: An inherited GIT_DIR makes an eval copy commit in the person's repository

## Files that change

- src/asdlc/io/evals.py
- tests/io/test_eval_runs.py

## Order of work

### Step 1: Run an eval copy's git commands without the repository's variables
- delivers: R1, R2, R3, R4

In `src/asdlc/io/evals.py`, add a function that gives the environment git is run with: a copy of `os.environ` that leaves out every name `git rev-parse --local-env-vars` prints. The names are asked of git, not written into the code. They can be asked once and kept, with `functools.cache` on the function that asks, while the environment is copied anew at each call. `os.environ` itself is not changed.

Give that environment as `env=` to both places in the file that start git: `_git` and `file_bytes`. That covers `make_copy` (its `init`, `fetch`, `checkout`, `add` and `commit` in the copy, and its `ls-files` in the person's repository), `ignores`, `ignored` and `file_bytes`. `run`, `src/asdlc/io/git.py`, `src/asdlc/cli.py` and `domain` do not change.

In `tests/io/test_eval_runs.py`, add one test on the `repository` fixture, parametrized over `GIT_DIR`, `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` and `GIT_COMMON_DIR`, and over a clean index and one with a change to a file staged. Set each variable to its absolute path in that repository: `.git` for `GIT_DIR` and `GIT_COMMON_DIR`, the repository's folder for `GIT_WORK_TREE`, `.git/index` and `.git/objects` for the other two. Commit a `CLAUDE.md` first, so that the copy has today's configuration to take.

The test makes one copy with the variable unset and one with it set, each in its own folder from `evals.new_folder()`, both at the commit `git.commit_at(repository, "main")` gives. Set the variable inside `monkeypatch.context()` around the `make_copy` call alone, because the `git` helper in `tests/conftest.py` inherits the environment and would follow it too. Before and after that call, record the person's branches (`for-each-ref`), index (`ls-files -s`), work tree (`evals.manifest`) and the files under `.git/objects`. The test fails on the code as it is now, so run it before the change to see that it does.

## Risks

- C2: the names git prints include `GIT_CONFIG_PARAMETERS` and `GIT_CONFIG_COUNT`, so the git commands of a copy stop seeing settings given through them. This was accepted in the spec. A case git then cannot read is refused.
- The same reaches the tests. `_no_background_git` in `tests/conftest.py` turns off background maintenance through `GIT_CONFIG_COUNT`, and its text says this reaches asdlc's own git. After this change it no longer reaches the git commands of a copy. A commit in a copy may then start maintenance in the background, as it can today for a person who has set none of these. No failure from this has been seen, since the change has not been run.
- C1: `src/asdlc/io/git.py` still follows the inherited variables. The spec keeps those commands out, so a whole `asdlc eval start` with `GIT_DIR` naming another repository would still read that one for `asdlc.claude` and a plugin checkout's commit. The proof below is of the copy, not of a whole command.
- The accepted spec of `interrupted-eval-run-recorded` changes how `_git` and `file_bytes` in the same file start git. Whichever of the two is built second has to keep the other's change in both places.
- There is one step. The part to take care over is the test: a `git` helper call made while the variable is still set would read the wrong thing and could pass for the wrong reason.

## Proof

All four are shown by the new test in `tests/io/test_eval_runs.py`, run with `uv run pytest tests/io/test_eval_runs.py`, and `just check` exits 0.

- R1: for each of the five variables, from a clean index and with a change staged, the person's branches, index and work tree after `make_copy` equal what they were before it.
- R2: with `GIT_DIR` set, `make_copy` returns true, the copy has a `.git` folder of its own, `git remote` in it prints nothing, and `HEAD~1` is the starting commit with nothing after `HEAD`.
- R3: with each of `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` and `GIT_COMMON_DIR` set, `make_copy` returns true and the copy's `HEAD^{tree}`, `HEAD~1`, `evals.manifest` and remotes equal those of the copy made with the variable unset, all read with the variable unset.
- R4: with `GIT_OBJECT_DIRECTORY` or `GIT_COMMON_DIR` set, the files under the person's `.git/objects` after `make_copy` are the same as before it.
