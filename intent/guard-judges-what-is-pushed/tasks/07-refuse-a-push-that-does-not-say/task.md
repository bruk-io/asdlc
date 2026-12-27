---
kind: task
step: 5
delivers: [R6, R7]
depends: [06-guard-hook-judges-each-ref]
size: 5
---
# Task: Refuse a push whose words do not say what it sends

## What to build

Step 5 of `intent/guard-judges-what-is-pushed/plan.md`. It is a 5 because it has to tell an expansion the shell would make from quoted text, follow switches and their folders, and add to the combined refusal. It uses the field `guard-ignores-cd` adds to mark a folder that is unknown, so check that work is on `main` and check the names there.

- In `src/asdlc/domain/shell.py`, have the push reading also give, for each push, the first word after `push` that holds a variable or a command substitution the shell would expand (not one in single quotes or backslashed), and each `git switch` or `git checkout` before it on the line, with its folder and whether that folder is unknown.
- In `src/asdlc/domain/guard.py`, add the function that refuses a push that has such a word, and a push with no refspec and none of `--all`, `--branches`, `--mirror` and `--tags`, or with `HEAD` or `@` as a source, when one of those switches is in the same repository or in a folder that is unknown. It takes plain data, the repository of the push and of each switch among it, and reads nothing.
- In `src/asdlc/cli.py`, `_guard_hook` resolves the folder of each push and of each switch before it with `git.repository` and passes the results to that function. A folder that the reading marks unknown, or for which `git.repository` gives None, is passed as unknown. A refused push is not judged: no facts or diff are read for it. Its refusal goes into the one JSON object, beside the denied branches and failed diffs of the line's other pushes.
- In `src/asdlc/presentation/hook.py`, add to that denial: the line does not say what the push sends; it names the variable, the substitution or the switching command; and it asks for the push as a command of its own with each branch written out.

The spec's C3 gives the limits that stay, and accepts that `git push origin "$(git branch --show-current)"`, `git checkout -- file && git push` and `git switch -c spec/a && git push -u origin spec/a` are refused. The git `pre-push` hook is not changed.

## Done when

- `tests/domain/test_shell.py` covers `"$BRANCH"`, `$(git branch --show-current)`, backquotes, a single-quoted `$`, and a switch before and after a push.
- `tests/domain/test_guard.py` covers both refusals, and shows `git switch x && git push origin spec/a` left to be judged.
- `tests/presentation/test_hook.py` shows the reason holds the cause and asks for the push on its own with each branch written out.
- `tests/test_cli.py`, with `guard_hook`, shows one denied line of each kind, a switch in another repository that leaves the push to be judged, and a line with a refused push and a denied one that gives one JSON object naming both.
