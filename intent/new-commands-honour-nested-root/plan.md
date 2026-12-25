---
kind: plan
---
# Plan: The new commands ignore a nested --root and write to the top-level intent folder

## Files that change

- src/asdlc/domain/roots.py
- src/asdlc/presentation/text.py
- src/asdlc/cli.py
- tests/domain/test_roots.py
- tests/test_cli.py
- tests/test_walk.py

## Order of work

### Step 1: The four new commands refuse a `--root` below the repository's top
- delivers: R1, R2, R3, R4

In `src/asdlc/domain/roots.py`, add a function beside `refusal` that takes a `Root` and says whether a new command refuses it: true only when `given` is true and `below` is neither None nor `"."`. Leave `refusal` as it is. Widen the module's docstring to cover a root that is written to as well as one that is read. Test it in `tests/domain/test_roots.py` on plain data: a given root below the top is refused, and these are not: a given top, no `--root` below the top, and a given root with no top.

In `src/asdlc/presentation/text.py`, add the wording beside `below_top`: it takes the top, says that `--root` is below the repository's top, names the top, and says that the new commands write only there. `below_top` speaks of a run with no `--root`, so do not reuse it.

In `src/asdlc/cli.py`, add a helper that builds the `Root` as `_refuse_root` does (`files.is_folder`, `options.root_given`, `git.inside_git_folder`, and `below` from `files.inside` against `git.top`), asks the new function, and raises `click.UsageError` with the new wording, which exits 2. Call it as the first statement of `intent_new`, `spec_new`, `plan_new` and `task_new`, so it comes before `_split`, `_repository`, `_on_branch` and `_record_start`. Do not put it in `_start`, and do not change `_top`, `_remote_library`, `_refuse_root` or `intent_close`.

In `tests/test_cli.py`:

- For each of `intent new`, `spec new`, `plan new` and `task new`, in a repository with `nested_project` and `known_to_git`, run the command with `--root` naming the nested folder. Assert exit status 2, an empty stdout, that stderr says `below the repository's top`, and that `refs_and_changes` reads the same before and after.
- Run `intent new` with no `--root` from the top (`monkeypatch.chdir`) and assert that it writes `intent/<slug>/intent.md` on the branch `intent/<slug>`.

In `tests/test_walk.py`, `run` always passes `--root` with the top. Run `test_an_intent_goes_from_a_spec_to_built` both that way and with no `--root` from the repository's folder (`monkeypatch.chdir`), so `spec new`, `plan new` and `task new` are covered both ways.

Run `just check`.

## Risks

- The one step is small. Its riskiest part is how "below the top" is worked out. `_repository` asks git with the environment as it is, while the check has to use `git.top`, which leaves `GIT_DIR` out. With `git.repository` in its place, a nested folder could read as a top when `GIT_DIR` is set.
- A check placed after `_on_branch` or `_record_start` would still exit 2 and yet leave a branch or a commit behind, which breaks R3. The test compares the refs for this reason.
- Anyone who passes a folder below the top to a new command, to find the repository from it, is now refused. That is the choice in C1 of the spec: refuse, not write under the nested root.
- C2 of the spec: `intent close` goes on writing under the top with a nested `--root`. This plan leaves it, as C2 says, for an intent of its own.
- `src/asdlc/cli.py` and `tests/test_cli.py` are shared with other work, so a merge with `main` may be needed before the change lands.

## Proof

- new-commands-honour-nested-root.R1: the test in `tests/test_cli.py` that runs each of the four new commands with a nested `--root` gets a non-zero exit and finds no file added.
- new-commands-honour-nested-root.R2: the same test asserts exit status 2 and the reason on stderr. The unit test in `tests/domain/test_roots.py` covers which roots are refused.
- new-commands-honour-nested-root.R3: the same test finds the branches, the current branch and `git status` unchanged.
- new-commands-honour-nested-root.R4: with `--root` naming the top, `test_intent_new_records_the_start_before_it_writes_the_file` in `tests/test_cli.py` and the walk in `tests/test_walk.py` pass, which check the path written and the branch. With no `--root`, the added test in `tests/test_cli.py` covers `intent new`, and the added run of the walk covers `spec new`, `plan new` and `task new`.
