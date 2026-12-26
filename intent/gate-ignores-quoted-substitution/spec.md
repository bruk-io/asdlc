---
kind: spec
---
# Spec: Text in single quotes is not read as a command by the merge gate

## Requirements

### R1: A `$(...)` that single quotes keep as text gets no command refused

With no grant, a main agent's `gh pr create --body 'Do not run $(gh pr merge 5) yourself'` and `git commit -m 'never $(git push origin main)'` are not refused, with `task/x` checked out. The same holds for such a `$(...)` anywhere the shell takes the single quotes as quoting, one inside an outer `$(...)` included. Two exceptions: the commands R3 names, and a line whose quoting cannot be read with certainty, which is one with a quote left open, a `$'...'`, or a here-document delimiter that is not a name, plain or wholly in one pair of quotes. A name is letters, digits and underscores, and does not start with a digit.

### R2: A substitution that the shell runs, and that the gate sees today, is still seen

Among them: one outside quotes; one in double quotes, also when single quotes stand inside the double quotes; one after a single quote that a backslash, double quotes, a comment or a here-document body makes an ordinary character; and one after a `$'...'` that holds `\'`.

### R3: A substitution in single quotes is still seen in a command that names a shell, `eval` or `trap`

A command names one when one of its own words, or the last path segment of one, is `bash`, `sh`, `zsh`, `dash`, `ksh`, `fish`, `$SHELL`, `${SHELL}`, `$BASH`, `${BASH}`, `eval` or `trap`, with any quotes around the word removed. Such a command is read as it is today, the substitutions nested inside its own included. `bash -c 'x=$(gh pr merge 5)'`, `"$BASH" -c 'x=$(gh pr merge 5)'`, `eval '$(gh pr merge 5)'`, `eval "$(echo '$(gh pr merge 5)')"`, `bash -c "$(echo 'x=$(gh pr merge 5)')"` and `trap 'x=$(git push origin main)' EXIT` are refused without a grant, as they are today.

## Design

What the code does today, read on `main` at 64be351: `parts` in `src/asdlc/domain/shell.py` splits a line into words with `shlex`, which removes the quotes, and `_substituted` then takes every `$(...)` in every word for a command. `acts` in `src/asdlc/domain/merge.py` judges what `parts` gives.

- `src/asdlc/domain/shell.py`: before the words are split, a scan of the line marks the `$` of each `$(` that stands inside single quotes. `_substituted` passes over a marked one, and the mark is turned back into `$` in the words `parts` gives, so `acts` reads the same words as today (R1).
- The scan follows the quoting as the shell does: a `$(` inside double quotes starts quoting of its own, and a quote in a comment, in a here-document body or behind a backslash opens nothing (R1, R2).
- When the scan cannot be sure of the quoting, it marks nothing in the whole line, which is then read as today. This covers a quote left open, a `$'...'`, and a `<<`, other than `<<<`, whose whole delimiter word, up to the next blank or operator, is not a plain or wholly quoted name, such as `<<\EOF`, `<<END-1` or `<<E'O'F`. The scan checks the whole word itself, because `_HEREDOC` matches the start of the last two (R2).
- In a command that names one of the words in R3, the marks are turned back before `_substituted` reads the words. Every substitution read out of them, at any depth, is then read with no new marks, so that the whole command is read as today. Turning back the outer marks alone is not enough: in `eval "$(echo '$(gh pr merge 5)')"` the reading of the inner `echo` would mark the `$(` again (R3).
- `push_folder`, which the guard reads by, and `programs`, which evals read by, do not change.
- `src/asdlc/domain/merge.py` does not change.
- `tests/domain/test_shell.py` covers each form R2 and R3 name. `tests/domain/test_merge.py` or `tests/test_gate.py` covers the two commands of R1.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A substitution that the shell would run is still seen. | R2 and R3. Not met where single-quoted text is run by a command that does not itself name one of the words in R3, such as `ssh host '...'`: see C1 |

## Open questions from intent

## Areas of concern

### C1: Single-quoted text can still be run, and the gate cannot name every way
- owner: Bruk Habtu

The intent asks that single-quoted text which only mentions a merge needs no grant, and that a substitution the shell would run is still seen. A shell keeps single-quoted text as it is, but the command that receives it may run it. R3 keeps the commands that name one of its words. Text that another command receives is no longer read, even where it does run. These are refused today, and would not be once this is built:

- `ssh host 'x=$(gh pr merge 5)'`
- `watch 'echo $(git push origin main)'`
- `su me -c 'x=$(gh pr merge 5)'`
- `git rebase -x 'x=$(gh pr merge 5)' main`
- `tcsh -c 'echo $(gh pr merge 5)'`, a shell that R3 does not name
- `echo '$(gh pr merge 5)' | sh`, where the pipe puts the shell in another command
- `cmd='x=$(gh pr merge 5)'; bash -c "$cmd"`, where the line names a shell, but not in the command that holds the quoted text

These are examples and not all of them: the list of commands that run their words has no end, so both cannot hold for every one.

Proposed: accept this. The gate stops accidents and is no sandbox, and the README already says `bash -c` gets past it. The other choices are a longer list, such as with `ssh`, `su` and `watch`, or reading a whole line as today when any part of it names a shell, which would keep the last two above and refuse more lines that only mention a merge.

### C2: `push-behind-shell-syntax-seen` designs the same reading
- owner: Bruk Habtu

That spec is accepted. It adds a function to `shell.py` that reads the guard's pushes, does not read a single-quoted `$(...)` there, and leaves `parts` reading for the merge gate as it does today. This spec changes what `parts` reads. Neither requirement contradicts the other, but two readings of single quotes could come to differ.

Proposed: whichever is built second uses the scan of the first, so there is one.

### C3: Other text that a shell keeps is still read as a command
- owner: Bruk Habtu

A `$` behind a backslash keeps a substitution from running, and the gate still refuses the line, as in `echo "\$(gh pr merge 5)"`. So does a line with a `$'...'` that holds `$(...)`. The intent's outcome names single quotes only.

Proposed: leave both to an intent of their own, if they turn out to get in the way.

### C4: Some substitutions that the shell runs are not seen today
- owner: Bruk Habtu

`echo "$(echo "it's")" "$(gh pr merge 5)"` and `echo $'it\'s' "$(gh pr merge 5)"` are not refused on `main`, because the reading loses its place in the quotes. R2 keeps what is seen today and does not ask for these.

Proposed: capture them as an intent of their own.
