---
kind: plan
---
# Plan: A push in a subshell, after then or &, or behind env or time is not judged

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/cli.py
- plugins/asdlc/hooks/hooks.json
- tests/domain/test_shell.py
- tests/test_cli.py
- tests/test_gate.py

## Order of work

### Step 1: Read every push of a line the way the shell runs it

Groundwork for step 2, and the riskiest step. In `src/asdlc/domain/shell.py`, add `push_folders(command: str) -> tuple[str, ...]`: one folder for each `git push` found, in order, and empty for none. It joins two readings. `push_folder` stays until step 2.

**Today's reading** is that of `push_folder`, on the line as written, giving every part that is a push, not only the first. Each push it finds is kept unless it is positively shown to be text (below). Whatever is not classified keeps today's answer.

**The new reading** adds the pushes of R1. It finds commands as `parts` does, and a push is `git`, git's options, then `push`, with the value of its own last `-C` as its folder, or "". It does not follow `cd`. So that it adds no text of R2, it differs from `parts` in three ways: a quoted or escaped `;`, `|`, `&`, `(` or `)` is a word; a single-quoted or backslashed `$(...)` is not read; and the body after a quoted or escaped delimiter, such as `<<\EOF` or `<<'END-1'`, is not read as commands. `parts` itself answers as it does today, because the merge gate reads it. A line `shlex` cannot read gets nothing from the new reading.

**Joined by place.** A push that both readings find at the same `git` in the line is one push, with the folder today's reading gives it (R3). It is never given twice with two folders.

**Positively text** is only what follows. A push that today's reading finds is dropped when it lies in:

- a comment;
- quoted words, words after a quoted or escaped operator, or a single-quoted or backslashed `$(...)`, where they belong to a command that does not run them: `echo`, `printf`, `grep`, the `-m` message of `git commit` or `git tag`, or the `--title` or `--body` of `gh`. So never `bash -c`, `sh -c`, `zsh -c` or `eval`;
- the body of a here-document whose receiver is known to read text: `cat`, `git` or `gh`. A `$(...)` or backticks in a body whose delimiter is not quoted still count.

In the last two bullets, the command's output must go to no other command: no pipe after it, or after a group around it. Nothing inside a real `$(...)`, `<(...)`, backticks, `${...}` or `((...))` is dropped, and a line the classifier cannot follow, such as one with an open quote, drops nothing.

`push_folders` raises on no input. Tests in `tests/domain/test_shell.py`:

- The intent's five forms, plain and with `git -C <folder>`, and a line with two pushes. The cases of the two tests of `push_folder` give the same answers, and a push both readings find is given once.
- Empty: a comment; `echo \; git push`; each of the five operators quoted and escaped before `git push`; `git push` on its own line inside a quoted `echo` argument, a `git commit -m` message and a `cat <<'EOF'` body.
- One push each: ``echo `true && git push origin main` ``; `bash -c` and `eval` with a quoted script, `;`-joined and over several lines; `git push` in the body of `bash <<EOF`, `dash <<EOF`, `source /dev/stdin <<EOF`, `sudo -s <<EOF`, `{ bash; } <<EOF` and `cat <<EOF | bash`; `$(`, `git push` and `)` on three lines in the body of `cat <<EOF`; `git -c user.name=$(id -un) push`.

### Step 2: Judge each push, and start the guard for every Bash command
- delivers: R1, R2, R3, R4

- In `src/asdlc/cli.py`, `_guard_hook` calls `push_folders` in place of `push_folder`. For each folder in turn it does what it does now: `git.repository(call.cwd / folder)`, `git.base`, `git.current_branch`, `guard`. A folder in no repository, or in one with no main, is passed over and the next one is judged. The hook writes one JSON object at most, so it writes `push_denial` for the first folder denied and stops.
- Remove `push_folder` from `src/asdlc/domain/shell.py`. Its reading stays as the private one that step 1 joins. Move its two tests in `tests/domain/test_shell.py` to `push_folders`.
- In `plugins/asdlc/hooks/hooks.json`, the two guard handlers become one with no `if`, with the same `command`, `timeout` and `onFailure`.
- In `tests/test_gate.py`, add a test that the guard has one handler before Bash and that it has no `if`. In `tests/test_cli.py`, with `guard_hook`: each of the five forms is denied on a branch the guard denies, and so is a line whose second push alone is denied.

## Risks

- Dropping a push wrongly lets one go unjudged that is judged today (R4). Step 1 is the riskiest for this reason, and drops only what it can positively show is text. A five-form push that the new reading misreads goes unjudged, as it does today.
- The price of that rule: text that is not classified, such as `python3 <<EOF` with `git push` in its body, is judged as today, though the new reading adds nothing there.
- The spec's design has one reading, found as `parts` finds it. This plan keeps today's beside it, so a shell given a here-document needs no reading of its own.
- `parts` is what the merge gate reads. `tests/domain/test_merge.py` and the tests of `parts` pass unchanged.
- With no `if`, the guard starts for every Bash command, one more process each time (C1). The time it adds was not measured. A crash in the reading would reach every command: `plugins/asdlc/scripts/run-gate` refuses one that mentions a push or a merge, and only warns for the rest.
- A failed install already refuses such commands through the merge gate, so this adds no refusal (C2). `run-gate` is not changed.
- A line with two pushes can be refused where it runs today (C3).
- `guard-ignores-cd` is not built, and its plan builds on `push_folder` and on the `if` filters, which this removes. The spec decides that this is built first and that plan revised before its tasks are cut (C4). That revision is not part of this plan.
- `time -p`, `env -i`, `bash -c`, backticks, aliases and scripts stay unjudged (C5).

## Proof

- R1: `tests/domain/test_shell.py`, the five forms give one push each, with the folder of `git -C` when there is one, and two pushes give two; `tests/test_cli.py`, each form and the second of two pushes are denied; `tests/test_gate.py`, the guard's handler has no `if`.
- R2: `tests/domain/test_shell.py`, the empty cases of step 1.
- R3: `tests/domain/test_shell.py`, plain pushes, with assignments and `-C`, give what `push_folder` gives today; `tests/test_cli.py`, the three tests of the guard hook pass unchanged.
- R4: `tests/domain/test_shell.py`, the cases of step 1 that give one push each.
- All of them: `just check` exits 0.
