---
kind: plan
---
# Plan: A push after a cd is judged in the checkout it pushes from

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/presentation/hook.py
- src/asdlc/cli.py
- tests/domain/test_shell.py
- tests/domain/test_merge.py
- tests/presentation/test_hook.py
- tests/test_cli.py

## Order of work

Both steps start from the code `push-behind-shell-syntax-seen` leaves, so that work is on `main` before this one is built. By its spec, one function in `src/asdlc/domain/shell.py` has taken the place of `push_folder`. It finds commands as `parts` does and gives the folder of every `git push`, without following `cd`; the guard judges each of them; and the guard's handler has no `if` filter. This plan calls it the push reading. It replaces what this intent's spec says in its design of `push_folder`, of two cases and of the `if` filters. Its R6 ended with `push-behind-shell-syntax-seen.R3`.

### Step 1: Read where each command of a line runs

Groundwork for step 2, and the riskiest step, because the merge gate and the guard both read lines this way (`parts` for `_merge_hook` in `src/asdlc/cli.py`, and the push reading for `_guard_hook`). It stays one reading: each change below is made where both use it, and what the push reading leaves as text stays text.

- Today `_commands` splits an unquoted `$(...)` at its parentheses, so `git -C $(pwd) push` is read as `git -C $`, `pwd` and `push`, and none of them is a push. It splits a backquoted command at its spaces, so `` git -C `git rev-parse --show-toplevel` push `` is not read as a push either. Have it keep each of the two, where it does not already, spaces, operators and quotes included, as part of the word it is written in, so that the words after it stay in the same command and `written` holds the folder as the line wrote it. So the merge gate still sees a backquoted command, `_commands`, which still sees the quoting, collects it too, but only when its backquotes are unquoted or in double quotes, and not escaped with a backslash: in single quotes they are text, and `_substituted`, which reads words with the quotes gone, cannot tell. The commands inside `$(...)` and backquotes are read in the word a redirect takes too, as in `> $(gh pr merge 5)`, which `_commands` now drops. One that is not closed is split as now.
- Today `_commands` drops `&&`, `||`, `;`, `|`, `&` and new lines alike. Have it give, in their place, as it gives parentheses, the pipe, the background `&`, and what else ends a list: `;` and a new line. A new line that follows `&&`, `||` or `|` with no command between ends nothing, whether `shlex` returns it in one token with the operator, as `&&\n`, or on its own. An operator in one token with a parenthesis, as `)&` or `);`, is given too. So `parts` knows where each `&&` and `||` list starts.
- The body of a here-document that a shell is given runs in that shell, so a `cd` in it ends with the body.
- A `cd` in any command of a pipeline moves nothing after the pipeline. A background `&` puts the folder back to what it was before the whole `&&` and `||` list it ends, so `cd x && ls & git push` pushes from where the line started, and `cd x; ls & git push` from `x`. A list inside parentheses or a substitution is its own, and the list around it carries on after. `||`, `&>` and `2>&1` are neither a pipe nor a background `&`.
- A `cd` with no folder goes to `~`.
- `Part` gains two fields, both with a default. The tests that compare whole `Part`s for lines with a `cd` then give them too: `written`, the folder as the last `cd`, `pushd`, `popd` or `git -C` wrote it, and `unknown`, true when the folder cannot be worked out.
- The folder is unknown when it is written with `$` or a backquote, when it is `cd -`, and after `pushd` or `popd`. A relative folder after an unknown one is unknown too. A `cd` or `git -C` to a path that starts with `/` or `~` is known again. The same holds for the folder of `git -C`.
- A subshell, a `$(...)` and a backquoted command start with the folder, `written` and `unknown` of where they are, and its end puts all three back.
- `folder` stays the string it is now where it can, including for a variable, so `_where` in `cli.py` judges a merge as it does today.

Tests go in `tests/domain/test_shell.py`, among them `git -C $(pwd) push`, `` git -C `git rev-parse --show-toplevel` push ``, `cd $(pwd)/x && git push` with `written` as `$(pwd)/x`, `cd a && ls & git push` and `cd a; ls & git push`, and in `tests/domain/test_merge.py` for a `gh pr merge` or a push to main after a pipeline, a background job and a `cd` with no folder, and for ``gh pr create --body 'Do not run `gh pr merge` yourself'`` and ``git commit -m 'never `git push origin main` by hand'``, which need no grant.

### Step 2: Follow cd for every push, or refuse it
- delivers: R1, R2, R3, R4, R5

- In `src/asdlc/domain/shell.py`, have the push reading take each push's folder from where step 1 says the command runs, so it follows `cd`, and give for each push its `folder`, `written` and `unknown`. No second function reads for pushes, and no line is read another way for lacking a `cd` (R1, R3).
- In `src/asdlc/presentation/hook.py`, add a function that gives the deny JSON of R5, as `push_denial` does: the folder could not be worked out, it names the folder as written, and it asks for the push as a command of its own, `git -C <absolute path> push`.
- In `src/asdlc/cli.py`, `_guard_hook` refuses a push with that message when it is `unknown`, or when `call.cwd / Path(folder).expanduser()` is not a folder (R4). Each of the others is judged as before this step. The hook writes one JSON object at most, so it stops at the first push it refuses (R3).

Tests: `tests/domain/test_shell.py` for the push reading, `tests/presentation/test_hook.py` for the words, and `tests/test_cli.py` with `guard_hook` for a `cd` into a second checkout, a line of two pushes where only the second is denied, and a `cd` to a folder that is not there.

## Risks

- The merge gate and the guard read through the same code, so a mistake in step 1 can let a merge or a push through, or refuse one that is allowed. The tests in `tests/domain/test_merge.py` have to pass unchanged, apart from those added.
- R4 refuses a push from a repository that does not use asdlc when its folder cannot be worked out (C1), and refuses lines that run today, such as a clone, a `cd` into it and a push (C2). Both are built as the requirement says.
- R4 also covers a plain push: `git -C "$DIR" push`, and `git -C` to a folder that is not there, are refused. `push-behind-shell-syntax-seen.R3` says what that work changes, so it still holds of that work, and `commit-and-push-judged` records that R4 stays in force (its C5). Every other plain push with no `cd`, `pushd` or `popd` is judged as before.
- `push-behind-shell-syntax-seen.R4` says a push today's reading finds is judged in the same checkout as today. R1 moves that checkout for a push after a `cd`, and R4 refuses one after `pushd` or `popd`. This plan keeps `push-behind-shell-syntax-seen.R4` for lines with none of the three, here-documents given to a shell and words holding `$(...)` included, and follows R1 and R4 of this spec for the rest. The two requirements read against each other there until one of the specs is revised.
- The guard still judges the branch checked out when the hook runs, not what the line pushes (C3).
- `env -C`, `git --git-dir`, `bash -c`, aliases, functions and scripts stay unread (C4).
- The spec's C5 accepted two readings of a command. With one reading, its examples, such as `env git push` in the session's own folder, are judged on any line, as `push-behind-shell-syntax-seen.R1` asks.
- With a failed install, a push after a `cd` from outside an asdlc repository still goes through (C6). `plugins/asdlc/scripts/run-gate` is not changed.
- The reading drops quotes, so a folder whose name really holds `$` or a backquote reads as unknown and is refused.

The areas of concern are the owner's to decide. No step waits on one, since each requirement is written; a different answer to C1 or C2 means revising the spec and step 2.

## Proof

- R1: `tests/domain/test_shell.py`, the push reading on `cd` followed by `&&`, `;` and a new line, a relative folder, `~`, a `cd` with no folder, and `git -C` after `cd`; `tests/test_cli.py`, a `cd` into a second checkout is denied for what that checkout holds.
- R2: `tests/domain/test_shell.py`, a `cd` in parentheses, in a pipeline, in a background job and in a here-document given to a shell does not move a later push, and a push inside the parentheses is read where the `cd` led. The guard's handler has no filter, which `tests/test_gate.py` covers since `push-behind-shell-syntax-seen`.
- R3: `tests/test_cli.py`, a line that changes folder, with two pushes of which only the second is denied, is refused.
- R4: `tests/domain/test_shell.py`, a variable, `$(...)` and backquotes, quoted and not, `cd -`, `pushd`, `popd` and the same in `git -C` are unknown, and a later absolute `cd` is not; `tests/test_cli.py`, a `cd` to a folder that is not there is denied.
- R5: `tests/presentation/test_hook.py`, the reason holds the folder as written and `git -C <absolute path> push`; `tests/domain/test_shell.py`, the push reading on `cd $(pwd)/x && git push` gives `$(pwd)/x` as `written`.
- `push-behind-shell-syntax-seen.R3` and R4: the tests that work added for the five forms, the plain pushes, the text that only mentions a push and the here-documents expect the same pushes and folders, changed only for the fields a push now has and for lines with a `cd`.
- All of them: `just check` exits 0.
