---
kind: task
step: 1
delivers: []
size: 5
---
# Task: A second reading of a line's pushes beside today's

## What to build

Step 1 of `intent/push-behind-shell-syntax-seen/plan.md`, which is groundwork for step 2: nothing calls the new function yet. It is a 5 because it reads shell syntax with many cases, where taking text for a command refuses a line that pushes nothing and missing a command leaves a push unjudged.

In `src/asdlc/domain/shell.py`, add `push_folders(command: str) -> tuple[str, ...]`: each folder that either of two readings gives, once, today's first, and empty when neither gives one. It never raises, whatever the line, so that a fault in the new reading never loses today's answer.

**Today's reading** is `push_folder`, called as it is. Do not change it, and drop or replace nothing it returns.

**The new reading** gives every push, with whether it is plain. It finds commands as `parts` does, and a push is `git`, git's options, then `push`, with the value of its own last `-C` as its folder, or "". It does not follow `cd`.

A push is **plain** when nothing but variable assignments comes before its `git`, after the start of the line or an `&&`, `||`, `;`, `|` or new line. A push after `&` or a parenthesis, inside `$(...)`, or behind a word such as `then`, `time` or `env`, is not plain. The parentheses of a `$(...)` in an assignment's value are part of that assignment, so the push in `A=$(date -u) git push` is plain. `parts` splits the line there, and today's reading gives nothing for it, so taking it for not plain would be wrong.

When the new reading finds one push and that push is plain, `push_folders` gives only what `push_folder` gives, none included. So `git push -o "a;b"`, which is not judged today, stays so.

So that it takes no text for a command, the new reading differs from `parts` in these ways:

- A quoted or escaped `;`, `|`, `&`, `(` or `)` is a word.
- A `$(...)` that is single-quoted, in `$'...'` or backslashed, in double quotes too, is not read.
- The words of an array assignment, `a=(...)`, are not a command.
- A here-document body ends only where the shell ends it, one with no closing line included, whatever quotes its delimiter has. `_body` in the same file already reads it so. A `<<` inside `((...))` or `$((...))` is a shift and starts no body.
- A body is read as commands only when the command it is written on is `bash`, `sh` or `zsh`, after what comes before a program is dropped, with no script and no `-c`. Its delimiter may be quoted or not.
- A line it cannot read, such as one with an open quote, gets nothing from it.

`parts` answers as it does today, because the merge gate reads it.

## Done when

- `push_folders(command: str) -> tuple[str, ...]` is in `src/asdlc/domain/shell.py`, gives each folder once with today's first, and holds whatever `push_folder` returns.
- `tests/domain/test_shell.py` shows one folder for each of `(git push)`, `if true; then git push; fi`, `true & git push`, `time git push` and `env git push`, and for each with `git -C <folder> push`, and both folders for a line with two pushes to two folders.
- Tests show a plain push gives what `push_folder` gives: with assignments, with `-C`, and `git push -o 'a;b'`, `git -C 'a;b' push` and `A=$(date -u) git push`, which give nothing.
- Tests show nothing for: a comment; each of `;`, `|`, `&`, `(` and `)`, quoted and escaped, before `git push`; `echo '$(git push)'` and `echo "\$(git push)"`; `a=(git push)`; and `(git push)` on its own line inside a quoted `echo` argument, a `git commit -m` message, a `cat <<'EOF'` body, a `cat <<\EOF` body and the body of `git commit -m "$(cat <<'EOF'`.
- Tests show one folder for each of: `(git push)` in the body of `bash <<EOF` and of `sh <<'EOF'`; `git -c user.name=$(id -un) push`; `git push` on its own line in the body of `bash <<EOF`; `(git push)` on the line after `echo $((1<<n))`.
- The cases of `push_folder`'s two tests give the same through `push_folders`.
- The tests of `push_folder` and `parts` and `tests/domain/test_merge.py` pass unchanged.
- `just check` exits 0.
