---
kind: task
step: 4
delivers: [R1, R2, R3, R4, R7, R8, R20]
depends: [01-closed-document, 02-read-as-closed, 03-no-new-work]
size: 5
---
# Task: asdlc intent close, and the close branch

## What to build

Plan step 4. This makes a closing possible, so it lands after asdlc honours one.

- `src/asdlc/domain/guard.py`: add `close/<slug>` to `prerequisite`, needing `intent/<slug>/intent.md`. Add a case to `rule` that allows `intent/<slug>/closed.md` when the intent is on main and the closing is not, and denies every other path. Name `close/<slug>` in the module's docstring and in the message that lists the branches.
- `src/asdlc/domain/tasks.py`: a pure function that picks, from the open pull requests (`Pull`), those on an `intent/`, `spec/`, `plan/`, `tasks/`, `task/` or `change/` branch of a slug.
- `src/asdlc/presentation/text.py`: the line for each such pull request, and the line that says they could not be listed.
- `src/asdlc/cli.py`: `asdlc intent close <slug>`, with `--author` defaulting to `git.user_name` and the `universal` flags. It asks `waiting` for `close/<slug>` before it makes or switches to a branch, since `_on_branch` does not for a branch that exists. It then gets onto the branch with `_on_branch`, writes `closed.md` with the title from `_title_of` through `_start`, and prints the path. On stderr it reports the pull requests from `_pulls`. It makes no commit, push or pull request.
- `src/asdlc/domain/measures.py`: add `close` to `_GATES`.
- `README.md`: the command, the branch, the `closed` stage and state, what closing does to requirements and tasks, and that an archive branch cannot move or delete a closed intent's documents.
- `CLAUDE.md`: "The loop" says a closing is added on `close/<slug>` and accepted by a person's merge.

It is a 5 because the command, the branch's rule, the pull request report, the measure and the docs are several moving parts. It is one task because the command and the branch are of no use without each other.

## Done when

- `just check` passes, and its output is in the pull request.
- `asdlc intent close <slug>` leaves the checkout on `close/<slug>` made from `main`, writes `closed.md` with git's `user.name` or `--author`, and prints its path alone.
- When `intent.md` is not on `main`, or `closed.md` already is, with or without a `close/<slug>` branch left over, it exits 1, says why, writes nothing and makes no branch.
- Open pull requests of the slug are named on stderr, and those of other slugs are not. When they cannot be listed it says so and still writes the file.
- A `close/<slug>` branch may change no file but `closed.md`, may not add it when the intent is not on `main`, and may not change one already on `main`.
- A merged `close/` pull request is counted in `gate-waiting`.
- `README.md` and `CLAUDE.md` describe the closing.
