---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 5
---
# Task: Judge the one-line form of a continued push as well as the line as written

## What to build

Step 1 of `intent/guard-misses-continued-pushes/plan.md`, which is the whole plan. Read it with `intent/guard-misses-continued-pushes/spec.md` (R1, R2, R3, C1, C2) before starting. The change is in `src/asdlc/domain/shell.py`, with its tests in `tests/domain/test_shell.py`.

Today `push_folder` splits a line at every line break, so a `git push` continued with a backslash is cut into parts. `read_pushes` does read it, but leaves one plain push that nothing moved to `push_folder`, which has no answer, so the hook judges nothing.

- Record which backslash line breaks the second reading passes over. `_Reading` gets a set of their places in the line as given, so it also gets an `offset`, which covers a here-document that `bash`, `sh` or `zsh` reads as its script. Record them wherever `_read_commands` and what it calls pass over one: in `_next`, in what `_operator` passes over inside an operator, and between a `$` and what follows it in `_read_expansion`. One in single quotes, in a comment or after an escaped backslash is never recorded. When `_past_arithmetic` finds that a `((` is two subshells, it puts the recorded places back as they were, as it does for the pushes, commits, switches and `where`.
- Add a private function that gives the pushes, whether `_read_commands` finished without raising (`_TooMuch` included) and the places recorded. `read_pushes` calls it and still gives the same value, nothing for a line it could not finish.
- Move what `push_folders` does today (`push_folder`, both readings of `patterns` and `_given`) into a private function that takes one line. `push_folders` gives its answer for the line as written. It then calls it on the one-line form too, and adds the records not already given, when the line holds a backslash and line break and either:
  - one of the two readings finds a push, and the one-line form takes out the places that reading recorded; or
  - the reading with `patterns` on does not finish. Then add the records of each of three one-line forms, in each of which a backslash and line break is one whose backslash is not itself escaped: one takes out each outside single quotes and comments, found by a simple scan; one takes out every one; and one takes out every one except where the physical line it ends holds a `#` at its start or after a space, a tab, `;`, `&`, `|`, `(` or `)`.
- Sort the records as they are sorted today, those of the folder `push_folder` gives for the line as written first.
- Do not use `_as_read` to make a one-line form: it also drops comments and the bodies of here-documents. `push_folder`, `parts`, `commits_before_push` and `_guard_hook` in `src/asdlc/cli.py` do not change.

Tests, each a unit test on plain strings:

- A push continued between words before `push`, before the remote and before the ref, inside `git`, inside `push` and after the last word. For each, `push_folders` of the continued line holds every judged record of its one-line form.
- The same after `git -C <folder>`, after a `cd`, after another push on the line, and in a here-document that `bash`, `sh` and `zsh` read, with a bare and with a quoted delimiter.
- A continued line that pushes nothing, in quoted words and in the body of a here-document given to `cat`, among them `echo "x; git push; y"` continued inside `push`, gives what it gives today.
- `echo # \` followed by a line with `git push` is judged as it is today.
- A continued push on a line the second reading cannot finish is judged: one for a quote left open, one for too much reading, one after a here-document given to `cat` that holds an apostrophe, one after `$'a\'b'`, one after a comment that ends in a backslash, and one after both such a here-document and such a comment.
- In `((echo a; : # c \`, then ` git push origin \`, then `spec/a) )`, the continued push is judged.

It is a 5 for these reasons. The places passed over have to be recorded at several points of the reading, and one that is missed leaves a continued push unjudged. A push judged today must not stop being judged, so the answer for the line as written is kept whole and records are only added. A line that pushes nothing must get no new refusal where it is read to its end.

The plan accepts these misses, so do not try to close them: a continued push that reaches a shell in a way the second reading does not follow, such as `cat <<EOF | bash` (C2), and an unfinished line that none of the three forms covers, such as `git push -o 'a #1' origin \` behind both a stray quote and a comment that ends in a backslash.

## Done when

- A push continued at each place R1 names, alone, after `git -C`, after a `cd`, after another push and in a here-document given to `bash`, `sh` or `zsh`, gives every judged record of its one-line form.
- A continued push on a line the second reading cannot finish is judged in each case listed above.
- Continued lines that push nothing and are read to their end, and `echo # \` followed by a `git push` line, give the same answer as before this task.
- The tests that were in `tests/domain/test_shell.py` and `tests/domain/test_guard.py` pass unchanged.
- `push_folder`, `parts`, `commits_before_push` and `src/asdlc/cli.py` are unchanged.
- `just check` passes.
