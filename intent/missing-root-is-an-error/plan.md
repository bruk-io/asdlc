---
kind: plan
---
# Plan: A --root that does not exist or a wrong working folder passes document check

## Files that change

- src/asdlc/cli.py
- src/asdlc/domain/roots.py (new)
- src/asdlc/io/files.py
- src/asdlc/io/git.py
- src/asdlc/presentation/text.py
- tests/domain/test_roots.py (new)
- tests/io/test_files.py
- tests/io/test_git.py
- tests/test_cli.py

## Order of work

### Step 1: Refuse a --root that does not exist
- delivers: R1, R2

In `src/asdlc/domain/roots.py` (new), add the decision for the two commands as a pure function: it takes plain facts about the root and returns why it is refused, or nothing. The first fact and refusal is that the root is not a folder. `domain` words nothing for the person, so return a value that says which refusal it is (an enum, as `build.Stop` is one) together with anything the message needs.

In `src/asdlc/io/files.py`, add a function that says whether a path is a folder. In `src/asdlc/presentation/text.py`, add the message for a missing folder, which names it.

In `src/asdlc/cli.py`, add a helper that reads the facts, calls the function in `roots` and raises `click.UsageError` with the message, which exits 2 with stdout empty, as `_top` does. Call it first in `document_check`, before `_checked`, and first in `requirement_list`, before `_requirements`. Do not put it in `_library` or `_requirements`: `requirement show` and other commands go through them and keep their behaviour.

Tests: the refusal and the pass in `tests/domain/test_roots.py` (new), the folder function in `tests/io/test_files.py`, and in `tests/test_cli.py` one run of each command with a `--root` that does not exist, asserting exit 2, the folder's name on stderr and an empty stdout.

### Step 2: Refuse a bare run below the repository's top
- delivers: R3, R4, R5, R6

This builds on the function and the helper of step 1.

In `src/asdlc/cli.py`, give `--root` in `universal` the click default `None`. In `wrapped`, set `Options.root` to `Path(".")` when the flag is absent, and add a field to `Options` that says whether it was given. Every other command then sees the same root as before.

In `src/asdlc/io/git.py`, add a function that says whether a folder is inside git's own folder, from `git rev-parse --is-inside-git-dir`. It is needed because `git rev-parse --show-toplevel` fails inside `.git/`, so `git.repository` gives no top there.

In `src/asdlc/domain/roots.py`, add the other facts: whether the flag was given, whether the root is inside git's own folder, and where the root sits below its repository's top (`files.inside(root, git.repository(root))`, or nothing where there is no repository). Refuse a root that was not given and is inside git's own folder, and one that was not given and is below the top. Read everything else as before: the top, any existing folder named by `--root`, and a folder in no git repository. No refusal looks for `intent/`.

In `src/asdlc/presentation/text.py`, add two messages. The one for a folder below the top names the top, and says to run the command there or to give `--root`. The one for a folder inside git's own folder says so, and says to run the command from the working tree or to give `--root`.

Tests:

- `tests/domain/test_roots.py`: each new refusal, and each case that is read, on plain data.
- `tests/io/test_git.py`: the new function on the `repository` fixture, at its top, in a folder below and inside `.git/`.
- `tests/test_cli.py`, using `monkeypatch.chdir`: a bare run of each command from a folder below the top and from inside `.git/`, one from a nested folder that holds its own `intent/`, and one of each with `--root` naming that folder. For R5, a bare `document check` and one with `--root` naming the top, in a repository with no `intent/` and nothing else for the check to find.

## Risks

- A bare run from inside `examples/claims` reads the example today and is refused after step 2. This is the choice in C1. `just check` and `.github/workflows/ci.yml` run `document check` from the top, bare or with `--root examples/claims`, and `plugins/asdlc/hooks/register.tsx` gives `--root` on its reads, so none of them should change.
- When `GIT_DIR` is set in the environment and `GIT_WORK_TREE` is not, `git rev-parse --show-toplevel` answers with the folder it was run in (tried from `src/` while writing this plan). A bare run below the top would then read as one at the top and pass unchecked, against R3 and R4. The spec's design does not cover this, so whoever builds step 2 should tell the owner and not settle it alone.
- Step 2 is the riskiest: it changes `universal`, which every command goes through. The full `just check` covers the other commands.
- Only `document check` and `requirement list` change, so the other reading commands still report an empty result for a missing or wrong folder (C2).
- A `--root` that names an existing folder with no `intent/` still passes (C3).

## Proof

- R1: the run in `tests/test_cli.py` of `document check` with a missing `--root` exits 2, names the folder on stderr and prints nothing on stdout.
- R2: the same for `requirement list`, in `tests/test_cli.py`.
- R3: the bare `document check` runs in `tests/test_cli.py` from a folder below the top, from a nested folder with its own `intent/` and from inside `.git/` exit 2.
- R4: the same runs of `requirement list`, in `tests/test_cli.py`.
- R5: the runs in `tests/test_cli.py` in a repository with no `intent/`, bare at the top and with `--root` naming the top, exit 0 and print nothing.
- R6: the runs in `tests/test_cli.py` with `--root` naming a nested folder read its documents: `requirement list` prints its requirements, and `document check -v` says how many documents it read there.

`just check` passes after each step.
