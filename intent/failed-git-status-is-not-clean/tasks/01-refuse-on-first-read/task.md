---
kind: task
step: 1
delivers: [R1, R2, R4, R5]
size: 3
---
# Task: Keep a failed git status apart from a clean checkout, and refuse on the first read

## What to build

Step 1 of `intent/failed-git-status-is-not-clean/plan.md`. Today `uncommitted` in `src/asdlc/io/git.py` runs `git status` through `_git`, which gives None for a command that fails, and `uncommitted` reads that as an empty answer, which means a clean checkout.

- `src/asdlc/io/git.py`: `uncommitted` runs `git status --porcelain -z --untracked-files=normal` itself, with `subprocess.run`, so that it has stderr. It hands back two plain values: the paths, and what git said. The second is None when git exited 0, and git's stderr, stripped, when it did not. None, and not an empty string, says it succeeded, because a failed git can print nothing. The paths are empty on a failure. `_git` does not change.
- `src/asdlc/domain/build.py`: `Found` gains a field `unreadable: str | None` beside `uncommitted`, holding what git said. A new function words the refusal from that text: git could not tell what is uncommitted, followed by what git printed. `_dirty` returns that refusal when `unreadable` is not None, and otherwise does what it does now. `start`, `resume` and `stop` already call `_dirty`, so the order of their reasons does not change.
- `src/asdlc/cli.py`: `read_start` calls `git.uncommitted` once and fills both fields from it. `task_stop` also calls it after the checks: here it takes the paths from the pair and behaves as it does now. Task `02-refuse-after-the-checks` changes that.
- `README.md`: the paragraph on `asdlc task start` that lists what it starts nothing with, and the paragraph on `asdlc task stop`, say that both refuse when git cannot say what is uncommitted.
- `tests/io/test_git.py`: the tests of `uncommitted` take the pair. A new one sets `status.showUntrackedFiles=bogus` in its own repository, with an untracked file, and checks that the second value is not None and names the setting. Run it first: the plan did not reproduce that this setting makes `git status` fail with `--untracked-files=normal` on the command line. If git does not fail, the tests need another way to make it fail.
- `tests/domain/test_build.py`: `CLEAR` gains `unreadable=None`. New tests give `start`, `resume` and `stop` a `Found` with `unreadable` set, and check that each refuses, that the reason holds that text, and that it does not say "uncommitted changes". One gives an empty string and checks that it still refuses. One checks that `resume` and `stop` still answer a merge in progress first.
- `tests/test_task_start.py`: the expected `Found` for a repository with no remote gains `unreadable=None`.

## Done when

- `uncommitted` hands back None as its second value when `git status` exits 0, and git's stderr with no paths when it does not.
- `start`, `resume` and `stop` refuse a `Found` with `unreadable` set, an empty string included, with `Stop.REFUSED`.
- That refusal says git could not tell what is uncommitted, holds what git printed, and does not say "uncommitted changes".
- `resume` and `stop` still answer a merge in progress on the task's branch first.
- A clean checkout still starts, resumes and stops as before.
- `README.md` says that `task start` and `task stop` refuse when git cannot say what is uncommitted.
- `just check` exits 0.
