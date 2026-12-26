---
kind: plan
---
# Plan: A push continued onto a second line is not judged

## Files that change

- src/asdlc/domain/shell.py
- tests/domain/test_shell.py

## Order of work

### Step 1: Judge the one-line form of a continued push as well as the line as written
- delivers: R1, R2, R3

All of this is in `src/asdlc/domain/shell.py`, with its tests in `tests/domain/test_shell.py`.

The second reading says which backslash line breaks it passed over. `_Reading` gets a list of their places in the line as given (a list so that `_past_arithmetic` can cut it back), to which `reading.offset` is added, which covers a here-document that `bash`, `sh` or `zsh` reads as its script. Record them wherever `_read_commands` and what it calls pass over one: in `_next`, in what `_operator` passes over inside an operator, and between a `$` and what follows it in `_read_expansion`. A backslash and line break in single quotes, in a comment or after an escaped backslash is never passed over this way, so it is never recorded. `_past_arithmetic` reads what follows a `((` as arithmetic first, where a `#` starts no comment, so a line break in a comment can be recorded there. When the `((` turns out to be two subshells, it puts the recorded places back as they were, as it does for the pushes, commits, switches and `where`.

The second reading says whether it reached the end. A private function gives the pushes, whether `_read_commands` finished without raising (`_TooMuch` included) and the places recorded. `read_pushes` calls it and still gives the same value, nothing for a line it could not finish.

`push_folders` keeps what it does today in a private function of one line, which puts `push_folder`, both readings of `patterns` and `_given` together. It gives that function's answer for the line as written. It then calls the same function on the one-line form, and adds the records not already given, when the line holds a backslash and line break and either:

- one of the two readings finds a push, and the one-line form takes out the places that reading recorded; or
- the reading with `patterns` on does not finish. Here there are three one-line forms, and the records of each are added. In each, a backslash and line break is one whose backslash is not itself escaped:
  - one takes out each backslash and line break outside single quotes and comments, found by a simple scan;
  - one takes out every backslash and line break;
  - one takes out every backslash and line break except where the physical line it ends holds a `#` at its start or after a space, a tab, `;`, `&`, `|`, `(` or `)`.

No one of the three is enough. A stray quote, as in a here-document that holds an apostrophe or after `$'a\'b'`, makes the scan keep a break that the shell drops. Taking out every break can join a push onto a comment that ends in a backslash. The third keeps that comment's break and does not follow quotes.

The records are sorted as they are today, those of the folder `push_folder` gives for the line as written first. `_as_read` is not used to make the one-line form, because it also drops comments and the bodies of here-documents. `push_folder`, `parts`, `commits_before_push` and `_guard_hook` in `src/asdlc/cli.py` do not change.

Tests, each a unit test on plain strings:

- A push continued between words before `push`, before the remote and before the ref, inside `git`, inside `push` and after the last word. For each, `push_folders` of the continued line holds every judged record of its one-line form.
- The same after `git -C <folder>`, after a `cd`, after another push on the line, and in a here-document that `bash`, `sh` and `zsh` read, with a bare and with a quoted delimiter.
- A continued line that pushes nothing, in quoted words and in the body of a here-document given to `cat`, among them `echo "x; git push; y"` continued inside `push`, gives what it gives today.
- `echo # \` followed by a line with `git push` is judged as it is today.
- A continued push on a line the second reading cannot finish, one for a quote left open and one for too much reading, is judged.
- A continued push on a line the second reading cannot finish is judged in each of these: after a here-document given to `cat` that holds an apostrophe; after `$'a\'b'`; after a comment that ends in a backslash; and after both such a here-document and such a comment.
- In `((echo a; : # c \`, then ` git push origin \`, then `spec/a) )`, the continued push is judged.
- A line with no continued line gives what it gives today: the tests that are there pass unchanged.

## Risks

- A push judged today could stop being judged. The answer for the line as written is kept whole and records are only added, so keep it that way.
- A place the reading passes over and does not record leaves a push continued there unjudged. This is the riskiest part, and the reason the tests continue the line at each place R1 names.
- Too many places taken out would refuse a line that pushes nothing (R2). On a line the reading finishes, only recorded places are taken out.
- On a line the reading cannot finish, the three one-line forms can refuse text that is not a push. The spec accepts that for such a line (C2), and R2 covers only a line read to its end.
- The three forms do not cover every unfinished line, which R1 does. A continued push stays unjudged when all of these hold: a stray quote misleads the scan, a comment before the push ends in a backslash, and a physical line of the push that ends in a backslash holds a `#` as the third form reads it, such as in `git push -o 'a #1' origin \`. The spec does not accept this miss.
- C2: a continued push that reaches a shell in a way the second reading does not follow, such as `cat <<EOF | bash`, stays unjudged. This work does not try to follow it.
- C1: a continued push of the checked-out branch to the same name is judged after this work, so it can be refused where it was not. The spec reads `guard-judges-what-is-pushed.R5` as leaving that open.
- The second reading runs again on each one-line form. There are at most two of them for a line it reads to its end and five for one it cannot finish, so a long continued line costs that many more readings. `_MOST_READ` still bounds each reading.

## Proof

All tests are in `tests/domain/test_shell.py`, run with `uv run pytest tests/domain/test_shell.py`, and `just check` passes.

- R1: the tests of a push continued at each place it names, in a folder, after a `cd`, in a here-document given to a shell and on a line the reading cannot finish, among them one after a here-document that holds an apostrophe. Each shows the records of the one-line form among those of the continued line.
- R2: the tests of continued lines that push nothing and of the kept backslash after a comment show the same answer as on `main` today.
- R3: the tests already in `tests/domain/test_shell.py` and `tests/domain/test_guard.py` pass unchanged.
