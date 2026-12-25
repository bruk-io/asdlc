---
kind: task
step: 2
delivers: [R1, R2, R3, R4]
depends: [01-mark-unaccepted]
size: 3
---
# Task: Read main in requirement list and requirement show

## What to build

Step 2 of the plan, on top of task `01-mark-unaccepted`, which gives `src/asdlc/domain/requirements.py` the progress `not accepted`, a function for the requirement ids that a set of documents holds, an argument of `requirements` for those ids, and a function for what belongs in the default list.

In `_requirements` in `src/asdlc/cli.py`, which `requirement list` and `requirement show` both call, go on reading the documents in the checkout. When `_main(options)` finds a repository with a `main`, also read the documents there with `_remote_library(options)`, which reads `origin/main`, or the local `main` when there is no `origin/main`, under the prefix of a `--root` below the top, and does not fetch. Pass their requirement ids to `requirements`. Do not pass its findings to `_warn_of`, which is about the checkout. When `_main` finds none, pass `None`.

In `requirement_list`, replace the test on `Standing.IN_FORCE` with the default-list function. `--all` still lists every requirement.

In `README.md`, the row for `asdlc requirement list` says that the default list leaves out a requirement that is not on `main`, and that `--all` lists it as `not accepted`.

In `tests/test_cli.py`, `test_a_named_folder_below_the_top_has_its_own_documents_read` lists a spec that `nested_project` writes and does not commit. Commit it to `main` in that test, so that it still checks which folder is read.

Left as they are, by the spec's areas of concern: no fetch is added and a requirement is matched by its id (C6), a spec that is not on `main` can still replace or retire an accepted requirement (C5), and `intent list` and `intent show` do not change (C2).

## Done when

- A new test in `tests/test_cli.py` on the `repository` fixture shows that a spec that is uncommitted, and one committed on a branch, is left out of `requirement list` and is `not accepted` under `--all`, with `--json` in both `state` and `progress`, and in `requirement show`.
- The same test shows that after the branch is merged into `main` the requirement reads `approved`.
- The same check passes for a `--root` below the top.
- A test shows that in a folder that is no repository the requirement is still listed as `approved`.
- `tests/test_walk.py` passes unchanged.
- The `README.md` row for `asdlc requirement list` says what the default list leaves out and what `--all` calls it.
- `just check` passes.
