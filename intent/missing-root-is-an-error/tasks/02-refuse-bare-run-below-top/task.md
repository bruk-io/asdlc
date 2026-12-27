---
kind: task
step: 2
delivers: [R3, R4, R5, R6]
depends: [01-refuse-missing-root]
size: 5
---
# Task: Refuse a bare run below the repository's top

## What to build

Step 2 of `intent/missing-root-is-an-error/plan.md`: a bare `asdlc document check` or `asdlc requirement list`, meaning with no `--root`, is refused from a folder below the repository's top or inside git's own folder. It builds on `src/asdlc/domain/roots.py` and the helper in `cli.py` from task `01-refuse-missing-root`. C1 in the spec records the choice to refuse rather than read the top.

It is a 5 because it changes `universal`, which every command goes through, asks git two new questions, and has to hold when `GIT_DIR` is inherited.

- `src/asdlc/cli.py`: give `--root` in `universal` the click default `None`. In `wrapped`, set `Options.root` to `Path(".")` when the flag is absent, and add a field to `Options` that says whether it was given. Every other command then sees the same root as before.
- `src/asdlc/io/git.py`: a function that says whether a folder is inside git's own folder, from `git rev-parse --is-inside-git-dir`, and a new function that gives the repository's top for these root facts. The first is needed because `git rev-parse --show-toplevel` fails inside `.git/`, so `git.repository` gives no top there.
- Neither of those two may be misled by an inherited `GIT_DIR`. With `GIT_DIR` set and no work tree named, by `GIT_WORK_TREE` or by `core.worktree`, git takes the folder it runs in as the top, so a bare run below the top would pass unchecked. Ask git with `GIT_DIR` removed from the environment when `GIT_WORK_TREE` is unset and `git config --get core.worktree` prints nothing, and with the environment as it is otherwise. Leave `repository` and the other callers of `_git` as they are.
- `src/asdlc/domain/roots.py`: add the other facts, which are whether the flag was given, whether the root is inside git's own folder, and where the root sits below its repository's top (`files.inside(root, top)`, with the top from the new function, or nothing where there is no repository). Refuse a root that was not given and is inside git's own folder, and one that was not given and is below the top. Everything else is read as before: the top, any existing folder named by `--root`, and a folder in no git repository. No refusal looks for `intent/`, so a `--root` that names an existing folder with no `intent/` still passes (C3).
- `src/asdlc/presentation/text.py`: two messages. The one for a folder below the top names the top, and says to run the command there or to give `--root`. The one for a folder inside git's own folder says so, and says to run the command from the working tree or to give `--root`.

A bare run from inside `examples/claims` reads the example today and is refused after this. `just check`, `.github/workflows/ci.yml` and `plugins/asdlc/hooks/register.tsx` should need no change.

## Done when

- A bare `asdlc document check` and a bare `asdlc requirement list` exit 2 from a folder below the top, from a nested folder that holds its own `intent/`, and from inside `.git/`, and each says why on stderr.
- With `--root` naming a nested folder that holds its own `intent/`, `requirement list` prints that folder's requirements and `document check -v` says how many documents it read there.
- In a repository with no `intent/` folder and nothing else for the check to find, `document check`, bare at the top and with `--root` naming the top, exits 0 and prints nothing.
- With `GIT_DIR` set to the repository's `.git` and `GIT_WORK_TREE` unset (`monkeypatch.setenv` and `delenv`), a test in `tests/io/test_git.py` shows that a folder below still gives the repository's top and that `.git/` is still inside git's own folder.
- `tests/io/test_git.py` covers the new functions on the `repository` fixture at its top, in a folder below and inside `.git/`.
- `tests/domain/test_roots.py` covers each new refusal and each case that is read, on plain data.
- `tests/test_cli.py`, using `monkeypatch.chdir`, covers the runs in the first three lines.
- No other command's behaviour changes.
- `just check` passes.
