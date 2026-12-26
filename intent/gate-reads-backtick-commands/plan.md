---
kind: plan
---
# Plan: The merge gate does not read commands inside backticks

## Files that change

- src/asdlc/domain/shell.py
- tests/domain/test_shell.py
- tests/domain/test_merge.py

## Order of work

### Step 1: Mark the backticks the shell runs and judge the command inside each
- delivers: R1, R2, R3, R4

All of the change is in `src/asdlc/domain/shell.py`, as the spec's design has it. `merge.py` and `cli.py` do not change: `_merge_hook` already takes what `parts` gives to `acts` and `refusal`.

**Mark the line.** Add a private function that takes the line as given, before `_as_read`, and returns the line to read and the commands it kept. It follows the shell's quoting:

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
- Nothing is added for backticks in single quotes, behind a backslash, in a comment, in a here-document body whose delimiter is quoted or escaped (`<<'EOF'`, `<<\EOF`, `<<'END-1'`), and in single quotes inside `"$(...)"` or inside a `$(...)` that is itself quoted or escaped. Compare with what `parts` gives today, not with nothing, because the bodies after `<<\EOF` and `<<'END-1'` are split into commands already (C5).

**Tests in `tests/domain/test_merge.py`**, with `task/x` checked out:

- The three commands of R1 and a nested one give their act, so `refusal` refuses them with no grant.
- `` echo "`git branch --show-current`" `` and ``x=`gh pr view 1` `` give none.
- A backtick push and a backtick merge are allowed to the main agent with a grant, and refused to a subagent.

## Risks

- The riskiest part is following the quoting. A mistake one way misses a command, and the other way refuses a line that ran before. The "nothing is added" tests hold the second.
- `parts` is what the merge gate reads for every Bash command, so a crash in the marking would reach all of them. When the hook fails, `plugins/asdlc/scripts/run-gate` refuses a command that mentions a merge or a push. The existing tests of `parts` and `acts` pass unchanged.
- `shlex` still splits the words inside unquoted backticks as part of the outer line, as today, so a `cd` there still moves the folder for the rest of the outer line. This step does not change that.
- `push-behind-shell-syntax-seen` is being built and changes the same file (C4). `gate-reads-past-command-prefixes` changes `_unwrapped`, and `gate-ignores-quoted-substitution` adds its own scan of the line's quoting. Whichever is built later merges `main` and, where there are two scans of the quoting, should end with one.
- Backticks in the body of an unquoted here-document stay unjudged (C1), and so does a push whose branch comes from backticks (C2).
- This adds no refusal when the install has failed (C3).

## Proof

- R1: `tests/domain/test_merge.py`, the three commands and the nested one are refused without a grant; `tests/domain/test_shell.py`, the command inside each form is given, the one after a comment included.
- R2: `tests/domain/test_shell.py`, the "nothing is added" cases.
- R3: `tests/domain/test_merge.py`, the two read-only lines give no act.
- R4: `tests/domain/test_merge.py`, the main agent with a grant is allowed and a subagent is refused.
- All of them: `just check` exits 0.
