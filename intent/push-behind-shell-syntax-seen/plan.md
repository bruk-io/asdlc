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

Groundwork for step 2, and the riskiest step. In `src/asdlc/domain/shell.py`, add `push_folders(command: str) -> tuple[str, ...]`: one folder for each `git push` the line runs, in order, and empty for none. `push_folder` stays until step 2.

It finds commands as `parts` does, through `_as_read`, `_commands`, `_substituted` and `_unwrapped`. A push is a command that is `git`, git's options, then `push`. Its folder is the value of its own last `-C`, or "" with none, as `push_folder` gives it. It is not `Part.folder`, which follows `cd` and joins two `-C`.

`parts` must answer every line as it does today, because the merge gate reads it. So each difference below applies only when `push_folders` asks for it, by a flag or a function of its own. Each was run against `parts` at ccd7d74, which gets it wrong for this use:

- A `;`, `|`, `&`, `(` or `)` that is quoted or escaped is a word and starts no command. `parts` finds a push in `echo ";" git push` and `grep -E "|" git push`.
- A `$(...)` in single quotes or behind a backslash is not read. `parts` reads `echo '$(git push)'`.
- A `$(...)` stays whole in the word it is written in, and is also read for pushes where the shell runs it. `parts` loses the push in `git -c user.name=$(id -un) push`.
- A `<<` inside quotes, outside any `$(...)` or backticks, starts no here-document. `parts` finds nothing in `echo "<<EOF"`, then `git push`, then `EOF`, on three lines. A `<<` inside a `$(...)` in double quotes still starts one, as in `git commit -m "$(cat <<'EOF' ...)"`.
- A `<<` inside `$((...))` or `((...))`, quoted or not, is a shift and starts no here-document. `parts` finds no push in `echo $((1 << n))`, then `git push`, then `n`, on three lines, or in the same with `(( x = 1 << n ))` first.
- Quoting inside a `$(...)`, a pair of backticks or a `${...}` is tracked on its own, apart from the quotes around it, and finding the closing `)`, backtick or `}` follows it. No `#` there ends the outer line. `parts` takes the `#` for a comment and finds no push in `git commit -m "$(echo "a #1")" && git push`, `x="$(echo " # ")"; git push`, ``echo "`echo "a #1"`" && git push`` or `echo "${x:-"a #1"}" && git push`. This reads no push inside backticks (C5).
- A delimiter may be quoted or escaped and hold other characters than a name does: `<<\EOF`, `<<'END-1'`. `_HEREDOC` matches neither, so `parts` reads those bodies as commands.
- The body of a here-document that a shell is given is read as commands, whatever its delimiter: the command it is attached to, or one it is piped to, is `bash`, `sh` or `zsh` once `_unwrapped`, by the name after any `/`. `parts` drops the body of `bash <<EOF`.
- When `shlex` cannot read the line (an open quote), answer as `push_folder` does today. The fallback in `_commands` splits at white space, so it gives `"/my` as the folder of `git -C "/my repo" push` followed by a line with an open quote.
- In `$'...'`, a backslash escapes the next character, so a `\'` there does not end the quote.

`push_folders` raises on no input. Tests in `tests/domain/test_shell.py`: each form above, the intent's five forms plain and with `git -C <folder>`, a line with two pushes, a comment, and each of the five operators quoted and escaped before `git push`. The two three-line shifts and the four lines with a `#` inside `"$(...)"`, backticks or `${...}` in double quotes give one push each. The cases of the two tests of `push_folder` are run through `push_folders` too, and give the same answers.

### Step 2: Judge each push, and start the guard for every Bash command
- delivers: R1, R2, R3, R4

- In `src/asdlc/cli.py`, `_guard_hook` calls `push_folders` in place of `push_folder`. For each folder in turn it does what it does now: `git.repository(call.cwd / folder)`, `git.base`, `git.current_branch`, `guard`. A folder in no repository, or in one with no main, is passed over and the next one is judged. The hook writes one JSON object at most, so it writes `push_denial` for the first folder denied and stops.
- Remove `push_folder` from `src/asdlc/domain/shell.py`. What step 1 needs of it for an unreadable line stays as a private function. Move its two tests in `tests/domain/test_shell.py` to `push_folders`.
- In `plugins/asdlc/hooks/hooks.json`, the two guard handlers become one with no `if`, with the same `command`, `timeout` and `onFailure`.
- In `tests/test_gate.py`, add a test that the guard has one handler before Bash and that it has no `if`. In `tests/test_cli.py`, with `guard_hook`: each of the five forms is denied on a branch the guard denies, and so is a line whose second push alone is denied.

## Risks

- A wrong reading can let a push go unjudged that is judged today. Step 1 is the riskiest for this reason, and the cases of today's tests are its floor. A quoting the reading misreads can still hide a plain push, against R3.
- `parts` is what the merge gate reads. `tests/domain/test_merge.py` and the tests of `parts` pass unchanged.
- With no `if`, the guard starts for every Bash command, one more process each time (C1). The time it adds was not measured. A crash in the reading would reach every command: `plugins/asdlc/scripts/run-gate` refuses one that mentions a push or a merge, and only warns for the rest.
- A failed install already refuses such commands through the merge gate, so this adds no refusal (C2). `run-gate` is not changed.
- A line with two pushes can be refused where it runs today (C3).
- `guard-ignores-cd` is not built, and its plan builds on `push_folder` and on the `if` filters, which this removes. The spec decides that this is built first and that plan revised before its tasks are cut (C4). That revision is not part of this plan.
- `time -p`, `env -i`, `bash -c`, backticks, aliases and scripts stay unjudged (C5).

## Proof

- R1: `tests/domain/test_shell.py`, the five forms give one push each, with the folder of `git -C` when there is one, and two pushes give two; `tests/test_cli.py`, each form and the second of two pushes are denied; `tests/test_gate.py`, the guard's handler has no `if`.
- R2: `tests/domain/test_shell.py`, `push_folders` is empty for quoted words, each quoted and escaped operator, a comment, a body no shell is given, a body with a quoted or escaped delimiter and no shell, and `'$(git push)'` and `\$(git push)`.
- R3: `tests/domain/test_shell.py`, plain pushes, with assignments and `-C`, give what `push_folder` gives today; `tests/test_cli.py`, the three tests of the guard hook pass unchanged.
- R4: `tests/domain/test_shell.py`, `bash <<EOF`, `bash <<'EOF'` and `cat <<EOF | bash` with `git push` in the body, `git -c user.name=$(id -un) push`, a push on a line before an open quote, `git commit -m "$(echo "a #1")" && git push`, `x="$(echo " # ")"; git push`, ``echo "`echo "a #1"`" && git push``, `echo "${x:-"a #1"}" && git push`, and `echo $((1 << n))` and `(( x = 1 << n ))`, each followed by a line with `git push` and a line with `n`.
- All of them: `just check` exits 0.
