---
kind: task
step: 4
delivers: [R6]
depends: [02-ask-about-the-repository]
size: 5
---
# Task: Refuse in run-gate when the hook cannot judge a write

## What to build

Step 4 of the plan: the fallback for when `asdlc hook run write` cannot run. This is a 5 because it reads JSON in `sh` and `awk`, asks GitHub a second time outside Python, and a mistake either lets a write reach `main` when asdlc is broken or refuses writes to other branches.

In `plugins/asdlc/scripts/run-gate`, when `$1` is `write` and the command is missing or fails, take a path of its own before the `case` on `merge`, `push` and `git/refs`. The `merge` and `guard` paths do not change.

- Read `owner`, `repo` and `branch` from the direct members of `tool_input`, with `awk`, which follows strings and nesting. A key or text inside another value, such as a file's content, is never read as one of the three. A value that holds a backslash, is not a string, or appears twice is not known.
- A branch that is known, and is not empty, `main` or `refs/heads/main`, is let through with a `systemMessage` that the call was not checked. A missing branch is taken as `main`, and so is one that is not known.
- Otherwise ask, in `sh`, whether the named repository's `main` holds `intent/`, with the program `git -C <cwd> config --get asdlc.gh` names, and `gh` when it names none. The calls and the answers are those of `02-ask-about-the-repository`: `api repos/<owner>/<repo>/contents/intent?ref=main` (a non-empty array is yes, an object is no), then on `HTTP 404` `api repos/<owner>/<repo>/branches/main` (success is no), and anything else is unknown. A name that holds anything but letters, digits, `-`, `_` and `.`, or that is `.` or `..`, is unknown, as is an owner or repository that is not known.
- A no exits 0. A yes or an unknown exits 2, with a reason on stderr that says the hook could not run, says when the repository could not be looked up, and tells the agent to ask the person.

A grant is not read on this path. An installed command from before the hook `write` existed exits with a failure, so it takes this path too.

`content` can be a whole file. An `awk` that takes the input a character at a time may be slow enough on a large one to pass the hook's 60 seconds, and a timeout blocks the call whatever its branch. Test with a large `content`.

The intents `old-install-judges-push` and `broken-install-refuses-only-pushes` also change `run-gate`. Keep any cases of theirs that are on `main` when this is built.

## Done when

- `tests/test_gate.py`, with the command missing and with it failing: each of `push_files`, `create_or_update_file` and `delete_file` is refused for `main` and for no branch.
- In the same two states, another branch exits 0, and a repository with no `intent/` on its `main` exits 0.
- An unknown answer is refused and the reason says the repository could not be looked up.
- A `content` that holds `"branch": "other"`, or an `owner` of its own, changes nothing.
- A call with a large `content` is answered well within 60 seconds.
- The existing tests of the `merge` and `guard` paths pass unchanged.
- `just check` passes.
