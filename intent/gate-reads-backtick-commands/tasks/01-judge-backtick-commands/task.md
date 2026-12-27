---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 5
---
# Task: Mark the backticks the shell runs and judge the command inside each

## What to build

The merge gate reads no command written inside backticks: `parts` in `src/asdlc/domain/shell.py` reads a command inside `$(...)` through `_substituted`, and has no reading of backticks. This task is step 1 of the plan, the whole of it, following the spec's design. All of the code change is in `src/asdlc/domain/shell.py`. `src/asdlc/domain/merge.py` and `src/asdlc/cli.py` do not change: `_merge_hook` already takes what `parts` gives to `acts` and `refusal`. Read `intent/gate-reads-backtick-commands/spec.md` for R1 to R4 and its areas of concern.

**Mark the line.** Add a private function that takes the line as given, before `_as_read`, and returns the line to read and the commands it kept. `_commands` takes the quotes off each word, so backticks have to be found before the line is split. It follows the shell's quoting:

- Single quotes and a backslash hide a backtick, and double quotes do not. A `$(...)` that the shell runs starts its own quoting, inside double quotes too. One that is single-quoted or escaped starts none.
- No backtick is marked in a comment or in a here-document body. The delimiter is read whole, whatever characters it holds, and `_body`, in the same file, finds where the body ends. A `<<<` starts no body, and neither does a `<<` inside `((...))` or `$((...))`. `_body` runs to the end of the line when nothing closes a body, so a shift taken for a here-document would hide every backtick after it.
- Before the opening backtick of each pair that the shell runs goes a marker, a number between two control characters that are first removed from the line. The command inside the pair is kept under that number, with the backslash taken off before a backtick, a backslash or a `$`.
- A comment that starts inside a pair is taken out of the returned line, up to the closing backtick and not past it.
- A backtick with no partner gives the rest of the line.

**Read what was marked.** Move the body of `parts` into a private function that takes the kept commands and marks nothing. `parts` keeps its signature: it marks the line, then calls that function.

- For each marker in a word, read the kept command as `parts` reads a line, so that it is marked in turn, in the folder the line has reached. A `cd` inside ends there.
- `_substituted` still recurses into the private function, so reading the inside of a `$(...)` marks nothing. A marker inside a `$(...)` that a word holds whole is read by that recursion only, so that each marked command is read once and in the folder it runs in.
- `_commands` leaves out the file a redirection names. It keeps that word's markers, as a token of their own.
- Take the markers off every word before `_unwrapped`, `cd` and `git -C` look at it, and drop a token that held only kept markers. The words of the line are then what they are today.

**Tests in `tests/domain/test_shell.py`**, on what `parts` gives:

- The command inside is given for backticks in an assignment, in double quotes, alone, nested with `\``, in the file a redirection names, inside a `$(...)` in double quotes, and after one that has no partner.
- `` echo `date # now` `gh pr merge 1` `` gives the merge.
- `echo $((1<<n))`, a line break and then `` `gh pr merge 1` `` gives the merge.
- A `cd` inside a marked command moves the commands after it in that command, and not the folder of the next marked command.
- Nothing is added for backticks in single quotes, behind a backslash, in a comment, in a here-document body whose delimiter is quoted or escaped (`<<'EOF'`, `<<\EOF`, `<<'END-1'`), and in single quotes inside `"$(...)"` or inside a `$(...)` that is itself quoted or escaped. Compare with what `parts` gives today, not with nothing, because the bodies after `<<\EOF` and `<<'END-1'` are split into commands already (C5 in the spec).

**Tests in `tests/domain/test_merge.py`**, with `task/x` checked out:

- The three commands of R1 and a nested one give their act, so `refusal` refuses them with no grant.
- `` echo "`git branch --show-current`" `` and ``x=`gh pr view 1` `` give none.
- A backtick push and a backtick merge are allowed to the main agent with a grant, and refused to a subagent.

**Left as it is.** Backticks in the body of an unquoted here-document stay unjudged (C1), as does a push whose branch comes from backticks (C2). No refusal is added for a failed install (C3). `shlex` still splits the words inside unquoted backticks as part of the outer line, so a `cd` there still moves the folder for the rest of the outer line.

**Why it is a 5.** It has several moving parts, the marking, the reading and the folders, and following the shell's quoting is uncertain: a mistake one way misses a command, and the other way refuses a line that ran before. `parts` reads every Bash command for the merge gate, so a crash in the marking would reach all of them. Other work changes the same file (C4): whichever is built later merges `main` and, where there are two scans of the line's quoting, should end with one.

## Done when

- With `task/x` checked out and no grant, ``x=`gh pr merge 1` ``, ``echo "`git push origin main`" ``, `` `git push origin main` `` and a nested backtick command are refused, and tests in `tests/domain/test_merge.py` show it (R1).
- ``echo `date # now` `gh pr merge 1` `` is refused (R1).
- Tests in `tests/domain/test_shell.py` show that `parts` adds nothing for the backticks the shell does not run, as listed above (R2).
- ``echo "`git branch --show-current`" `` and ``x=`gh pr view 1` `` give no act (R3).
- With a grant, a backtick push and a backtick merge are allowed to the main agent and refused to a subagent (R4).
- `src/asdlc/domain/merge.py` and `src/asdlc/cli.py` are unchanged.
- The tests of `parts` and `acts` that were there before pass unchanged.
- `just check` exits 0.
