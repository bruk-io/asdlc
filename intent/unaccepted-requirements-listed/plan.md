---
kind: plan
---
# Plan: A requirement nobody has accepted is listed as approved

## Files that change

- src/asdlc/domain/requirements.py
- src/asdlc/presentation/text.py
- src/asdlc/cli.py
- README.md
- tests/domain/test_requirements.py
- tests/presentation/test_text.py
- tests/test_cli.py

## Order of work

### Step 1: Decide which requirements are not accepted

This is groundwork for step 2. Nothing a command prints changes yet.

In `src/asdlc/domain/requirements.py`:

- Add `Progress.NOT_ACCEPTED`, with the value `not accepted`.
- Add a function that takes documents and returns the ids of the requirements their specs hold, each qualified by its slug as `requirements` does it. `cli.py` will give it the documents on `main`.
- Give `requirements` an argument for those ids, `None` by default. With `None`, nothing is marked, so `src/asdlc/domain/lint.py` and every other caller go on as they are. With a set, an empty one too, a requirement whose id is not in it has the progress `not accepted`, whatever it would otherwise read as. Its standing is worked out as now.
- Add a function that says whether a requirement belongs in the default list: its standing is in force and its progress is not `not accepted`.

In `src/asdlc/presentation/text.py`, `state` gives `not accepted` for such a requirement before it looks at the standing, so a replaced or retired one that is not on `main` reads `not accepted` too. `src/asdlc/presentation/data.py` needs no edit: it takes `state` from that function and `progress` from the requirement.

Tests: in `tests/domain/test_requirements.py`, on plain documents, a requirement that would read as approved, planned, in tasks or built is marked when its id is not given, is not marked when it is, nothing is marked with `None`, and a marked one is not in the default list. In `tests/presentation/test_text.py`, a marked requirement that is replaced prints `not accepted`.

### Step 2: Read `main` in `requirement list` and `requirement show`
- delivers: R1, R2, R3, R4

In `_requirements` in `src/asdlc/cli.py`, which both commands call, go on reading the documents in the checkout. When `_main(options)` finds a repository with a `main`, also read the documents there with `_remote_library(options)`, which reads `origin/main`, or the local `main` when there is no `origin/main`, under the prefix of a `--root` below the top, and does not fetch. Pass their requirement ids to `requirements`. Do not pass its findings to `_warn_of`, which is about the checkout. When `_main` finds none, pass `None`.

In `requirement_list`, replace the test on `Standing.IN_FORCE` with the function from step 1. `--all` still lists every requirement.

In `README.md`, the row for `asdlc requirement list` says that the default list leaves out a requirement that is not on `main`, and that `--all` lists it as `not accepted`.

Tests, in `tests/test_cli.py`:

- `test_a_named_folder_below_the_top_has_its_own_documents_read` lists a spec that `nested_project` writes and does not commit. Commit it to `main` in that test, so that it still checks which folder is read.
- Add a test on the `repository` fixture: a spec that is uncommitted, then committed on a branch, is left out of `requirement list`, is `not accepted` under `--all`, with `--json` in both `state` and `progress`, and in `requirement show`. After the branch is merged into `main` it reads `approved`.
- Add the same check for a `--root` below the top.
- Add a test that in a folder that is no repository the requirement is still listed as `approved`.

## Risks

- Step 2 is the riskiest: it changes what `requirement list` prints for anyone working on a spec that is not merged, the `generating-a-spec` skill included.
- C6: `main` is as last fetched, so a spec merged since then reads as not accepted until a fetch. A requirement is matched by its id, so one reworded on a branch counts as accepted.
- C5: a spec that is not on `main` can still take an accepted requirement out of the default list. This work leaves that as it is.
- C3: with no `main`, nothing is marked. A `main` that cannot be found in a shallow or narrow clone reads the same way.
- C2: `intent list` and `intent show` are not changed here.
- The `/asdlc` progress pane reads `requirement list --all`. It will show a marked requirement as `not accepted`, and still count it in its intent's total, since its standing does not change.
- The tests on `examples/claims` read this repository's `main`, so a branch that adds a requirement to the example will see it as not accepted there until it is merged.

## Proof

- `unaccepted-requirements-listed.R1`: the new test in `tests/test_cli.py`: with the spec uncommitted or on an unmerged branch, neither `state` nor `progress` is `approved`, with and without `--all`, at the top and below it.
- `unaccepted-requirements-listed.R2`: the same test after the merge reads `approved`, and `tests/test_walk.py` passes unchanged, with `approved`, `planned` and later states read from documents on `main`.
- `unaccepted-requirements-listed.R3`: the same test: the id is not in the default list and is `not accepted` under `--all`. The domain test in `tests/domain/test_requirements.py` covers approved, planned, in tasks and built.
- `unaccepted-requirements-listed.R4`: the same test: `requirement show` gives the state that `requirement list --all` gives.
- `just check` passes. As the owner's check in C4: after `asdlc spec new <slug>` for an intent on `main`, `asdlc requirement list` does not give `<slug>.R1` as `approved`, and does once the spec is merged and fetched.
