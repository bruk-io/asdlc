---
kind: plan
---
# Plan: A push in a subshell, after then or &, or behind env or time is not judged

This plan follows the spec's design as revised in pull request 518: `push_folder` stays as it is, and a second reading is added beside it.

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/cli.py
- plugins/asdlc/hooks/hooks.json
- CLAUDE.md
- tests/domain/test_shell.py
- tests/test_cli.py
- tests/test_gate.py

## Order of work

### Step 1: Add a second reading of a line's pushes beside today's

Groundwork for step 2, and the riskiest step. In `src/asdlc/domain/shell.py`, add `push_folders(command: str) -> tuple[str, ...]`: each folder that either of two readings gives, once, today's first, and empty when neither gives one.

**Today's reading** is `push_folder`, called as it is. It is not changed, and nothing it returns is dropped or replaced.

**The new reading** gives every push, with whether it is plain. It finds commands as `parts` does, and a push is `git`, git's options, then `push`, with the value of its own last `-C` as its folder, or "". It does not follow `cd`.

- **Plain.** Nothing but variable assignments comes before the push's `git`, after the start of the line or an `&&`, `||`, `;`, `|` or new line. A push after `&` or a parenthesis, inside `$(...)`, or behind a word such as `then`, `time` or `env`, is not plain. The parentheses of a `$(...)` in an assignment's value are part of that assignment, so the push in `A=$(date -u) git push` is plain. `parts` splits the line there, and today's reading gives nothing for it, so taking it for not plain would break R3.
- **When it adds nothing.** When it finds one push and that push is plain, `push_folders` gives only what `push_folder` gives, none included. So `git push -o "a;b"`, which is not judged today, stays so (R3).

So that it takes no text for a command (R2), it differs from `parts` in these ways:

- A quoted or escaped `;`, `|`, `&`, `(` or `)` is a word.
- A `$(...)` that is single-quoted, in `$'...'` or backslashed, in double quotes too, is not read.
- The words of an array assignment, `a=(...)`, are not a command.
- A here-document body ends only where the shell ends it, one with no closing line included, whatever quotes its delimiter has. `_body` in the same file already reads it so. A `<<` inside `((...))` or `$((...))` is a shift and starts no body.
- A body is read as commands only when the command it is written on is `bash`, `sh` or `zsh`, after what comes before a program is dropped, with no script and no `-c`. Its delimiter may be quoted or not.
- A line it cannot read, such as one with an open quote, gets nothing from it.

`parts` answers as it does today, because the merge gate reads it. `push_folders` never raises, whatever the line, so that a fault in the new reading never loses today's answer.

Tests in `tests/domain/test_shell.py`. The tests of `push_folder` stay unchanged.

- The intent's five forms, plain and with `git -C <folder>`, give one folder each. A line with two pushes to two folders gives both.
- A plain push gives what `push_folder` gives: with assignments, with `-C`, and `git push -o 'a;b'`, `git -C 'a;b' push` and `A=$(date -u) git push`, which give nothing.
- Empty: a comment; each of the five operators quoted and escaped before `git push` (today's reading takes `echo \; git push` and `echo \| git push` for a push and keeps doing so, so an escaped `;` or `|` is shown with `env git push`); `echo '$(git push)'` and `echo "\$(git push)"`; `a=(git push)`; `(git push)` on its own line inside a quoted `echo` argument, a `git commit -m` message, a `cat <<'EOF'` body, a `cat <<\EOF` body and the body of `git commit -m "$(cat <<'EOF'`.
- One folder each: `(git push)` in the body of `bash <<EOF` and of `sh <<'EOF'`; `git -c user.name=$(id -un) push`; `git push` on its own line in the body of `bash <<EOF`; `(git push)` on the line after `echo $((1<<n))`.

### Step 2: Judge each folder, and start the guard for every Bash command
- delivers: R1, R2, R3, R4

- In `src/asdlc/cli.py`, `_guard_hook` calls `push_folders` in place of `push_folder`. For each folder in turn it does what it does now: `git.repository(call.cwd / folder)`, `git.base`, `git.documents_on`, `_uses_asdlc`, `git.current_branch`, `git.changed_since`, `guard`. A folder in no repository, in one with no main, or in one that does not use asdlc, is passed over and the next one is judged: each `return` for these today becomes a `continue`. The hook writes one JSON object at most, so it writes `push_denial` for the first folder denied and stops.
- In `plugins/asdlc/hooks/hooks.json`, the two guard handlers become one with no `if`, with the same `command`, `timeout` and `onFailure`.
- In `tests/test_gate.py`, add a test that the guard has one handler before Bash and that it has no `if`. In `tests/test_cli.py`, with `guard_hook`: each of the five forms is denied on a branch the guard denies, and so is a line whose second push alone is denied, its first push being to a repository that does not use asdlc.
- In `CLAUDE.md`, the Layout section says the guard runs before `git push` or `git -C <folder> push`. Say it runs before every Bash command and judges the lines that push.

## Risks

- A push that `push_folder` finds today is judged whatever the new reading does (R4). A push of the five forms that the new reading misreads goes unjudged, as it does today.
- A new reading that takes text for a command refuses a line that pushes nothing (R2). The empty cases of step 1 are what holds this.
- With no `if`, the guard starts for every Bash command, so text that `push_folder` takes for a push, such as a `git push` line in a multi-line commit message, is likely refused on a branch the guard denies, where the hook does not start today (the spec's C6). It was not tried.
- The five forms in a body that reaches a shell another way, such as `cat <<EOF | bash` or `source /dev/stdin <<EOF`, stay unjudged, as do `time -p`, `env -i`, `bash -c`, backticks, aliases and scripts (C5).
- `parts` is what the merge gate reads. `tests/domain/test_merge.py` and the tests of `parts` pass unchanged.
- Each Bash command costs one more process (C1). The time it adds was not measured. A crash in either reading would reach every command: `plugins/asdlc/scripts/run-gate` refuses one that mentions a push or a merge, and only warns for the rest.
- A failed install already refuses such commands through the merge gate, so this adds no refusal (C2). `run-gate` is not changed.
- A line with two pushes can be refused where it runs today (C3).
- `guard-ignores-cd` is not built, and its plan builds its own `push_folders` beside `push_folder` and relies on the `if` filters. The spec decides that this is built first and that plan revised before its tasks are cut (C4). That revision is not part of this plan.

## Proof

- R1: `tests/domain/test_shell.py`, the five forms and the line with two pushes; `tests/test_cli.py`, each form and the second of two pushes are denied; `tests/test_gate.py`, the guard's handler has no `if`.
- R2: `tests/domain/test_shell.py`, the empty cases of step 1.
- R3: `tests/domain/test_shell.py`, the plain pushes of step 1; `tests/test_cli.py`, the tests of the guard hook in that file pass unchanged.
- R4: `push_folders` holds whatever `push_folder` returns. `tests/domain/test_shell.py`, the cases of `push_folder`'s two tests give the same through `push_folders`, and so do the here-document and `$(...)` cases of step 1.
- All of them: `just check` exits 0.
