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

### Step 1: Read where each command of a line runs

Groundwork for step 2, and the riskiest step, because the merge gate reads the same function (`parts` in `src/asdlc/domain/shell.py`, called by `_merge_hook` in `src/asdlc/cli.py`).

- `_commands` splits an unquoted `$(...)` at its parentheses, so `git -C $(pwd) push` is read as `git -C $`, `pwd` and `push`, and none of them is a push. It splits a backquoted command at its spaces, so `` git -C `git rev-parse --show-toplevel` push `` is not read as a push either. Have it keep each of the two, spaces, operators and quotes included, as part of the word it is written in, so that the words after it stay in the same command and `written` holds the folder as the line wrote it. So the merge gate still sees a backquoted command, `_commands`, which still sees the quoting, collects it too, but only when its backquotes are unquoted or in double quotes, and not escaped with a backslash: in single quotes they are text, and `_substituted`, which reads words with the quotes gone, cannot tell. The commands inside `$(...)` and backquotes are read in the word a redirect takes too, as in `> $(gh pr merge 5)`, which `_commands` now drops. One that is not closed is split as now.
- `_commands` now drops `&&`, `||`, `;`, `|`, `&` and new lines alike. Have it give, in their place, as it gives parentheses, the pipe, the background `&`, and what else ends a list: `;` and a new line. A new line that follows `&&`, `||` or `|` with no command between ends nothing, whether `shlex` returns it in one token with the operator, as `&&\n`, or on its own. An operator in one token with a parenthesis, as `)&` or `);`, is given too. So `parts` knows where each `&&` and `||` list starts.
- A `cd` in any command of a pipeline moves nothing after the pipeline. A background `&` puts the folder back to what it was before the whole `&&` and `||` list it ends, so `cd x && ls & git push` pushes from where the line started, and `cd x; ls & git push` from `x`. A list inside parentheses or a substitution is its own, and the list around it carries on after. `||`, `&>` and `2>&1` are neither a pipe nor a background `&`.
- A `cd` with no folder goes to `~`.
- `Part` gains two fields, both with a default. The tests that compare whole `Part`s for lines with a `cd` then give them too: `written`, the folder as the last `cd`, `pushd`, `popd` or `git -C` wrote it, and `unknown`, true when the folder cannot be worked out.
- The folder is unknown when it is written with `$` or a backquote, when it is `cd -`, and after `pushd` or `popd`. A relative folder after an unknown one is unknown too. A `cd` or `git -C` to a path that starts with `/` or `~` is known again. The same holds for the folder of `git -C`.
- A subshell, a `$(...)` and a backquoted command start with the folder, `written` and `unknown` of where they are, and its end puts all three back.
- `folder` stays the string it is now where it can, including for a variable, so `_where` in `cli.py` judges a merge as it does today.

Tests go in `tests/domain/test_shell.py`, among them `git -C $(pwd) push`, `` git -C `git rev-parse --show-toplevel` push ``, `cd $(pwd)/x && git push` with `written` as `$(pwd)/x`, `cd a && ls & git push` and `cd a; ls & git push`, and in `tests/domain/test_merge.py` for a `gh pr merge` or a push to main after a pipeline, a background job and a `cd` with no folder, and for ``gh pr create --body 'Do not run `gh pr merge` yourself'`` and ``git commit -m 'never `git push origin main` by hand'``, which need no grant.

### Step 2: Judge every push of a line, or refuse it
- delivers: R1, R2, R3, R4, R5, R6

First, try whether the guard starts at all on `(cd <clone> && git push)`: run that line in a Claude Code session that has the plugin, on a branch the guard denies (C4). The filters in `plugins/asdlc/hooks/hooks.json` are `Bash(git push*)` and `Bash(git -C * push*)`, and the documentation does not say they look inside parentheses. Write what happened in the pull request. If the guard does not start, stop: the spec's design says the filters stay, so R2 needs the spec revised first.

- In `src/asdlc/domain/shell.py`, add `push_folders(command: str)`, which gives a tuple with one record for each push: its `folder`, `written` and `unknown`. It is empty for a line with no push. A line with no `cd`, `pushd`, `popd` or `git -C` as a command, inside `$(...)` and parentheses too, is answered by `push_folder`, which does not change (R6). Every other line is read with `parts`, and every part that is `git`, its options, then `push` is one record (R1, R3).
- In `src/asdlc/presentation/hook.py`, add a function that gives the deny JSON of R5, as `push_denial` does: the folder could not be worked out, it names the folder as written, and it asks for the push as a command of its own, `git -C <absolute path> push`.
- In `src/asdlc/cli.py`, `_guard_hook` calls `push_folders` in place of `push_folder`. A push is refused with that message when it is `unknown`, or when `call.cwd / Path(folder).expanduser()` is not a folder (R4). Each of the others is judged as one is now: `git.repository`, `git.base`, `git.current_branch`, `guard`. A folder in no repository, or in one with no main, is let through. The hook writes one JSON object at most, so it stops at the first push it refuses (R3).

Tests: `tests/domain/test_shell.py` for `push_folders`, `tests/presentation/test_hook.py` for the words, and `tests/test_cli.py` with `guard_hook` for a `cd` into a second checkout, a line of two pushes where only the second is denied, and a `cd` to a folder that is not there.

## Risks

- `parts` is what the merge gate reads, so a mistake in step 1 can let a merge through without a grant, or refuse one that is allowed. The tests in `tests/domain/test_merge.py` have to pass unchanged, apart from those added.
- R4 refuses a push from a repository that does not use asdlc when its folder cannot be worked out (C1), and refuses lines that run today, such as a clone, a `cd` into it and a push (C2). Both are built as the requirement says.
- The guard still judges the branch checked out when the hook runs, not what the line pushes (C3).
- `env -C`, `git --git-dir`, `bash -c`, aliases, functions and scripts stay unread (C4).
- Lines that change folder are read with `parts`, which sees pushes that `push_folder` does not, so some pushes from the session's own folder are judged that are not today (C5). Two readings of a command stay in the code.
- With a failed install, a push after a `cd` from outside an asdlc repository still goes through (C6). `plugins/asdlc/scripts/run-gate` is not changed.
- The reading drops quotes, so a folder whose name really holds `$` or a backquote reads as unknown and is refused.

The areas of concern are the owner's to decide. No step waits on one, since each requirement is written; a different answer to C1, C2 or C5 means revising the spec and step 2.

## Proof

- R1: `tests/domain/test_shell.py`, `push_folders` on `cd` followed by `&&`, `;` and a new line, a relative folder, `~`, a `cd` with no folder, and `git -C` after `cd`; `tests/test_cli.py`, a `cd` into a second checkout is denied for what that checkout holds.
- R2: `tests/domain/test_shell.py`, a `cd` in parentheses, in a pipeline and in a background job does not move a later push, and a push inside the parentheses is read where the `cd` led. The trial at the start of step 2 shows whether the hook starts for it.
- R3: `tests/test_cli.py`, a line with two pushes of which only the second is denied is refused.
- R4: `tests/domain/test_shell.py`, a variable, `$(...)` and backquotes, quoted and not, `cd -`, `pushd`, `popd` and the same in `git -C` are unknown, and a later absolute `cd` is not; `tests/test_cli.py`, a `cd` to a folder that is not there is denied.
- R5: `tests/presentation/test_hook.py`, the reason holds the folder as written and `git -C <absolute path> push`; `tests/domain/test_shell.py`, `push_folders` on `cd $(pwd)/x && git push` gives `$(pwd)/x` as `written`.
- R6: `tests/domain/test_shell.py`, on lines with no `cd`, `pushd`, `popd` or `git -C`, `push_folders` agrees with `push_folder`, `env git push` and `(git push)` included; the tests of `push_folder` and of the guard hook pass unchanged.
- All of them: `just check` exits 0.
