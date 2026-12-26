---
kind: task
step: 2
delivers: [R1, R2, R3]
depends: [01-single-quoted-scan]
size: 5
---
# Task: Read a single-quoted substitution in a message, title or body as text

## What to build

Step 2 of `intent/gate-ignores-quoted-substitution/plan.md`. It is a 5 because it has several moving parts (marking, which words keep marks, how `_substituted` reads them, commands that run their text), and a mistake in any of them lets a merge through or keeps refusing a message.

All in `src/asdlc/domain/shell.py`. `src/asdlc/domain/merge.py`, `push_folder` and `programs` do not change. It uses `single_quoted` from task `01-single-quoted-scan`.

**Marking.** `parts` puts a mark, a private-use character, in place of each `$` that `single_quoted` gives, and then reads the line as it does today. A line that already holds that character is not marked. The scan runs once, on the whole line: the reading of an inner `$(...)` is a private function that `parts` calls and that marks nothing. Every word of every `Part`, and the word a `cd` or `git -C` names a folder by, has the mark turned back into `$`, so `merge.acts` reads the same words as today.

**The values that keep their marks.** After `_unwrapped`, a command's value words are:

- for `git commit`, with git's own options before `commit` passed over as `parts` passes them now: the word after `--message`, after `-m`, or after a cluster that ends in `m` (`-am`); and a word that holds the value itself, `--message=...`, `-m...` or `-am...`. The letters before the `m` in a cluster are only options that take no value.
- for `gh pr create`, `gh pr edit`, `gh pr comment`, `gh pr review`, `gh issue create`, `gh issue edit` and `gh issue comment`: the word after `--title`, `-t`, `--body` or `-b`, and a word that holds the value itself, such as `--body=...`.

Nothing after a `--` is a value.

**Reading the substitutions of a word.** `_substituted` finds both a `$(` and a marked one, outermost first:

- A `$(...)` that is not marked is read as today, and the marks inside it stay, so that the inner command's own words are judged by the same rules. This is what makes `echo "$(git commit -m '$(gh pr merge 5)')"` pass (R1).
- A marked one in a value word is not read (R1). Only its own marker is passed over, not its span: the search goes on inside it for a `$(` that is not marked. The shell runs such a one when it is joined into the same word, as in `'$('"$(gh pr merge 5)"')'` (R2).
- A marked one in any other word is read, with every mark inside it turned back (R2).

The spec's design says the marks of a word that is not a value are turned back before `_substituted` reads it. Read literally for a whole word, that would refuse a commit message inside an outer `$(...)`, which R1 says is not refused. So the plan turns back only a single-quoted substitution's own marks and those inside it. Follow the plan.

**A command that runs its text.** A command names a shell, `eval` or `trap` when one of its words, or the last path segment of one, is `bash`, `sh`, `zsh`, `dash`, `ksh`, `fish`, `$SHELL`, `${SHELL}`, `$BASH`, `${BASH}`, `eval` or `trap`, with any quotes around the word removed. In such a command every mark in every word is turned back before `_substituted` reads the words, so nothing read out of them, at any depth, holds one (R3).

## Done when

Tests in `tests/domain/test_merge.py` use its `acts` helper with `task/x`.

- No act for `gh pr create --body 'Do not run $(gh pr merge 5) yourself'` and `git commit -m 'never $(git push origin main)'`.
- No act for the same text with `git commit -am` and `--message=`; for each of the seven `gh` commands with `--body` or `--title`, and with `-b` and `-t`; and for `echo "$(git commit -m '$(gh pr merge 5)')"`.
- Still an act for `echo $(gh pr merge 5)`, the same in double quotes, and in single quotes inside double quotes; for one after a `'` that a backslash, double quotes, a comment or a here-document body makes ordinary; and for one after a `$'...'` that holds `\'`.
- Still an act for the six lines R3 of the spec names: `bash -c 'x=$(gh pr merge 5)'`, `"$BASH" -c 'x=$(gh pr merge 5)'`, `eval '$(gh pr merge 5)'`, `eval "$(echo '$(gh pr merge 5)')"`, `bash -c "$(echo 'x=$(gh pr merge 5)')"` and `trap 'x=$(git push origin main)' EXIT`.
- Still an act for `ssh host 'x=$(gh pr merge 5)'`, `echo '$(gh pr merge 5)' | sh` and `gh pr create --label '$(gh pr merge 5)'`.
- Still an act for `git commit -m '$('"$(gh pr merge 5)"')'`, `git commit -m 'costs $('"$(gh pr merge 5)"` and `gh pr create --body 'costs $('"$(gh pr merge 5)"`.
- `src/asdlc/domain/merge.py`, `push_folder` and `programs` are unchanged.
- The existing tests of `parts` and of `tests/domain/test_merge.py` pass unchanged, as do the tests of any pushes reading from `push-behind-shell-syntax-seen` that is on `main`.
- `just check` exits 0.
