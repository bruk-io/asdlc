---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 3
---
# Task: The four new commands refuse a --root below the repository's top

## What to build

Build Step 1 of `intent/new-commands-honour-nested-root/plan.md`: `asdlc intent new`, `spec new`, `plan new` and `task new` refuse a `--root` below the repository's top. Today each takes such a `--root` only as a way to find the repository, and writes under the top's `intent/`. The spec's C1 records the choice to refuse rather than write under the nested root.

- `src/asdlc/domain/roots.py`: add a function beside `refusal` that takes a `Root` and says whether a new command refuses it: true only when `given` is true and `below` is neither None nor `"."`. Leave `refusal` as it is. Widen the module's docstring to cover a root that is written to as well as one that is read.
- `src/asdlc/presentation/text.py`: add the wording beside `below_top`. It takes the top, says that `--root` is below the repository's top, names the top, and says that the new commands write only there. `below_top` speaks of a run with no `--root`, so do not reuse it.
- `src/asdlc/cli.py`: add a helper that builds the `Root` as `_refuse_root` does (`files.is_folder`, `options.root_given`, `git.inside_git_folder`, and `below` from `files.inside` against `git.top`), asks the new function, and raises `click.UsageError` with the new wording, which exits 2. Call it as the first statement of `intent_new`, `spec_new`, `plan_new` and `task_new`, so it comes before `_split`, `_repository`, `_on_branch` and `_record_start`. Use `git.top`, not `git.repository`: with `GIT_DIR` set, a nested folder could otherwise read as a top. Do not put the check in `_start`, and do not change `_top`, `_remote_library`, `_refuse_root` or `intent_close`.
- `tests/domain/test_roots.py`: on plain data, a given root below the top is refused, and these are not: a given top, no `--root` below the top, and a given root with no top.
- `tests/test_cli.py`: for each of the four commands, in a repository with `nested_project` and `known_to_git`, run it with `--root` naming the nested folder. Assert exit status 2, an empty stdout, that stderr says `below the repository's top`, and that `refs_and_changes` reads the same before and after. Also run `intent new` with no `--root` from the top (`monkeypatch.chdir`) and assert that it writes `intent/<slug>/intent.md` on the branch `intent/<slug>`.
- `tests/test_walk.py`: `run` always passes `--root` with the top. Run `test_an_intent_goes_from_a_spec_to_built` both that way and with no `--root` from the repository's folder (`monkeypatch.chdir`), so `spec new`, `plan new` and `task new` are covered both ways.

`intent close` also writes under the top with a nested `--root`. The spec's C2 leaves it for an intent of its own.

## Done when

- Each of `intent new`, `spec new`, `plan new` and `task new`, given a `--root` below the repository's top, exits 2, prints nothing on stdout and says on stderr that `--root` is below the top, naming the top.
- After each of those refusals the refs, the current branch and `git status` are as they were.
- With `--root` naming the top, and with no `--root` run from the top, the new commands write the same document on the same branch as before.
- A run with no `--root` from a folder below the top is not refused.
- `refusal` in `domain/roots.py`, `_top`, `_remote_library`, `_refuse_root` and `intent_close` are unchanged.
- The unit, command and walk tests described above exist, and `just check` passes.
