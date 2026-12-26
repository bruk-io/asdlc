---
kind: plan
---
# Plan: Text in single quotes is not read as a command by the merge gate

## Files that change

- src/asdlc/domain/shell.py
- tests/domain/test_shell.py
- tests/domain/test_merge.py

## Order of work

### Step 1: Read which `$(...)` of a line stand inside single quotes

Groundwork for step 2, and the riskiest step. In `src/asdlc/domain/shell.py`, add `single_quoted(command: str) -> frozenset[int]`: the position in the line of the `$` of each `$(` that stands inside single quotes, as the shell reads the line. Nothing calls it yet.

The scan follows the quoting as the shell does:

- A backslash outside single quotes makes the next character ordinary.
- Inside double quotes a `'` is ordinary. A `$(` there starts quoting of its own, up to its closing parenthesis.
- A `#` that starts a word begins a comment, in which a quote opens nothing.
- A here-document body opens no quoting, and nothing in it is given. A body with no closing line runs to the end of the line. `<<<` starts no body, and neither does a `<<` between `((` and `))`.

It gives the empty set for the whole line when it cannot be sure of the quoting:

- a quote left open;
- a `$'...'`;
- a `<<`, other than `<<<`, whose whole delimiter word, up to the next blank or operator, is not a name, plain or wholly in one pair of quotes. A name is letters, digits and underscores, and does not start with a digit. The scan checks the whole word itself and does not use `_HEREDOC`, which matches the start of `<<END-1` and `<<E'O'F`.

Two more forms can make a scan lose its place: the `)` of a `case` pattern inside a `$(...)`, and quoting inside backticks that stand outside single quotes. For each, the scan either follows the form as the shell does, or gives the empty set for the whole line. It never gives a `$(` that the shell runs.

As built, it reads only a line made of simple forms: words, quotes, `$name`, `$(...)`, and `;`, `&&`, `||`, `|` or a new line between commands. It gives the empty set for any other line, so for every line with a comment, a redirect or a here-document, parentheses, braces, brackets, backticks, `$'...'`, a line continuation or the word `case`. Where this step says such a form is followed, it is given nothing instead. It is a reading of its own, not the one `pushes` uses, which guesses at those forms.

It also gives nothing when double quotes inside a `$(...)` that is in double quotes hold a blank, an operator or a quote. Step 2 found that `parts` splits words there, so `bash -c "$(echo "x; git commit -m " '$(gh pr merge 5)')"` would have its mark in the message of a `git commit` that is only text `bash` runs, and R2 would not hold.

For the same reason it gives nothing for a line with a quoted or escaped word made only of operator characters, such as `';'`, which would be taken for the end of a command; with words of a command after a `$(...)` that is outside quotes, or a shell, `eval` or `trap` named before one; and with a double quote, or a parenthesis alone, in single quotes in a `$(...)` that is in double quotes. Such a line is refused as before.

Before writing it, see whether task `01-second-push-reading` of `push-behind-shell-syntax-seen` is on `main`, because it reads single quotes too. When it is, use the scan it wrote and give it the name and the answer above, without changing what its tests expect (C2). When it is not, that task is the one to use this scan.

Tests in `tests/domain/test_shell.py`: a `$(` in single quotes is given, one in a `$(...)` in double quotes included. None is given for one outside quotes, one in double quotes, one in double quotes with single quotes inside them, one after a `'` that a backslash, double quotes, a comment or a here-document body makes ordinary, and for each line the scan cannot be sure of. None is given either for these two lines, one of each of the two forms above, so the answer is the same whether the scan follows the form or gives the empty set:

- `echo "$(case a in a) echo "'$(gh pr merge 5)'";; esac)"`
- `` echo "`echo "'$(gh pr merge 5)'"`" ``

### Step 2: Read a single-quoted substitution in a message, title or body as text
- delivers: R1, R2, R3

All in `src/asdlc/domain/shell.py`. `src/asdlc/domain/merge.py`, `push_folder` and `programs` do not change.

**Marking.** `parts` puts a mark, a private-use character, in place of each `$` that `single_quoted` gives, and then reads the line as it does today. A line that already holds that character is not marked. The scan runs once, on the whole line: the reading of an inner `$(...)` is a private function that `parts` calls and that marks nothing. Every word of every `Part`, and the word a `cd` or `git -C` names a folder by, has the mark turned back into `$`, so `merge.acts` reads the same words as today.

**The values that keep their marks.** After `_unwrapped`, a command's value words are:

- for `git commit`, with git's own options before `commit` passed over as `parts` passes them now: the word after `--message`, after `-m`, or after a cluster that ends in `m` (`-am`); and a word that holds the value itself, `--message=...`, `-m...` or `-am...`. The letters before the `m` in a cluster are only options that take no value.
- for `gh pr create`, `gh pr edit`, `gh pr comment`, `gh pr review`, `gh issue create`, `gh issue edit` and `gh issue comment`: the word after `--title`, `-t`, `--body` or `-b`, and a word that holds the value itself, such as `--body=...`.

Nothing after a `--` is a value.

**Reading the substitutions of a word.** `_substituted` finds both a `$(` and a marked one, outermost first:

- a `$(...)` that is not marked is read as today, and the marks inside it stay, so that the inner command's own words are judged by the same rules. This is what makes `echo "$(git commit -m '$(gh pr merge 5)')"` pass (R1).
- a marked one in a value word is not read (R1). Only its own marker is passed over, not its span: the search goes on inside it for a `$(` that is not marked. The shell runs such a one when it is joined into the same word, as in `'$('"$(gh pr merge 5)"')'` (R2).
- a marked one in any other word is read, with every mark inside it turned back (R2).

The spec's design says the marks of a word that is not a value are turned back before `_substituted` reads it. Read literally for a whole word, that would refuse a commit message inside an outer `$(...)`, which R1 says is not refused. So here only a single-quoted substitution's own marks, and those inside it, are turned back.

**A command that runs its text.** A command names a shell, `eval` or `trap` when one of its words, or the last path segment of one, is `bash`, `sh`, `zsh`, `dash`, `ksh`, `fish`, `$SHELL`, `${SHELL}`, `$BASH`, `${BASH}`, `eval` or `trap`. In such a command every mark in every word is turned back before `_substituted` reads the words, so nothing read out of them, at any depth, holds one (R3).

Tests in `tests/domain/test_merge.py`, on the `acts` helper with `task/x`:

- No act: the intent's two lines; `git commit -am` and `--message=` with the same text; each of the seven `gh` commands with `--body` or `--title`, and `-b` and `-t`; `echo "$(git commit -m '$(gh pr merge 5)')"`.
- Refused as today: `echo $(gh pr merge 5)`, the same in double quotes, and in single quotes inside double quotes; one after a `'` that a backslash, double quotes, a comment or a here-document body makes ordinary; one after a `$'...'` that holds `\'`; the six lines R3 names; `ssh host 'x=$(gh pr merge 5)'`; `echo '$(gh pr merge 5)' | sh`; `gh pr create --label '$(gh pr merge 5)'`; and these three, in which the shell runs a `$(...)` joined to single-quoted text: `git commit -m '$('"$(gh pr merge 5)"')'`, `git commit -m 'costs $('"$(gh pr merge 5)"` and `gh pr create --body 'costs $('"$(gh pr merge 5)"`.

## Risks

- A mark on a `$(` that the shell runs lets a merge through (R2). Step 1 is the riskiest for this. A `case` pattern's `)` inside a `$(...)`, and quoting inside backticks, are places where a scan can lose its place, so step 1 has the scan follow each or give nothing for the line.
- Single-quoted text can be run by the command that receives it. Only the named values are read as text, so every other command is read as today (C1). A line that only mentions a merge elsewhere stays refused.
- `push-behind-shell-syntax-seen` reads commands as `parts` does. Whichever is built second uses the scan of the first (C2), and its tests of `parts` and of the pushes must pass unchanged.
- A `$` behind a backslash, and a line with a `$'...'`, stay refused (C3).
- A substitution that the gate misses today stays missed (C4).

## Proof

- R1: `tests/domain/test_merge.py`, the lines with no act.
- R2: `tests/domain/test_merge.py`, the refused lines, the three with a `$(...)` joined to single-quoted text included; `tests/domain/test_shell.py`, the lines `single_quoted` gives nothing for, the `case` line and the backtick line included. The tests of `parts` and the rest of `tests/domain/test_merge.py` pass unchanged.
- R3: `tests/domain/test_merge.py`, the six lines R3 names.
- All of them: `just check` exits 0.
