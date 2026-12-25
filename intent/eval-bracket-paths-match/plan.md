---
kind: plan
---
# Plan: A may_change path with square brackets does not match its own file

## Files that change

- src/asdlc/domain/evals.py
- src/asdlc/io/git.py
- tests/domain/test_eval_cases.py
- tests/io/test_git.py

## Order of work

### Step 1: Let an entry of `may_change` cover the path it spells
- delivers: R1, R3, R4

In `src/asdlc/domain/evals.py`, `outside` will count a file as covered when its path is equal to an entry, beside the `fnmatchcase` match and the folder prefix that are there now. Both of those stay as they are, so a bracketed entry goes on being read as a set of characters too, as C1 of the spec decided. Change the docstring of `outside` to say that an entry covers a file by spelling it, matching it or being a folder above it. `asdlc eval start` in `src/asdlc/cli.py` already calls `outside` and needs no change.

In `tests/domain/test_eval_cases.py`, beside `test_a_change_is_outside_unless_a_pattern_or_a_folder_covers_it`, add tests on plain data:

- `app/[id]/page.tsx` is not outside `["app/[id]/page.tsx"]`.
- `app/i/page.tsx` and `app/d/page.tsx` are still not outside that entry.
- `app/x/page.tsx` is outside it.

### Step 2: Read the changed paths from git as they are
- delivers: R2

In `src/asdlc/io/git.py`, `changes_between` will run its `git diff --no-renames --name-status` with `-z` and read the output as bytes, so it does not go through `_git`, which reads text and translates line endings. The output is a status letter and a path, each ended by a NUL. Split it on NUL, take the fields in pairs, decode each path as UTF-8 and leave out a pair whose path does not decode. It still returns `(status letter, path)` pairs, and an empty tuple when git fails. Its one caller is `asdlc eval new` in `src/asdlc/cli.py`, which needs no change.

`drafted` and `written` in `src/asdlc/domain/evals.py` keep each path as it is, as C2 of the spec decided, and need no change.

In `tests/io/test_git.py`, add a test on the `repository` fixture that commits files whose names hold square brackets, a double quote, a backslash and a tab, and checks that `changes_between` gives each name exactly. Add a second test for a path that is not UTF-8, beside an ordinary file: only the ordinary file is given. macOS will not make such a file on disk, so build that commit in the index, with `git update-index --add --cacheinfo` and `git commit`.

In `tests/domain/test_eval_cases.py`, add a test that a case drafted from a `Merged` whose `changed` holds those names, then written with `written` and read back with `read`, has each name in `may_change` and none of them outside it, by `outside`.

## Risks

- The riskiest step is step 2. `changes_between` changes how it reads git, and a mistake in pairing the NUL-separated fields would shift every status and path. The test already in `tests/io/test_git.py` that calls it, and the new one, cover that.
- A pull request whose changed paths are all not UTF-8 would draft a case with an empty `may_change`, which `read` refuses with "it has no `may_change`". The plan adds nothing for it.
- C1 of the spec: a drafted case with a bracketed path still passes a run that changed one of the other files the set reading allows. This is accepted there.

## Proof

- R1: the test in `tests/domain/test_eval_cases.py` that `app/[id]/page.tsx` is not outside its own entry.
- R2: the two tests in `tests/io/test_git.py` on the names git gives, and the draft, write and read test in `tests/domain/test_eval_cases.py`.
- R3: `test_a_change_is_outside_unless_a_pattern_or_a_folder_covers_it` still passes, and the test that the files `app/i/page.tsx` and `app/d/page.tsx` are still allowed passes.
- R4: the same existing test still reports `justfile`, and the test that `app/x/page.tsx` is outside passes.
- All of them: `just check` exits 0.
