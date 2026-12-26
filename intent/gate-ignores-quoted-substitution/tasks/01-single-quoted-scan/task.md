---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Read which $(...) of a line stand inside single quotes

## What to build

Step 1 of `intent/gate-ignores-quoted-substitution/plan.md`, which is groundwork for step 2: nothing calls the new function yet. It is a 5 because it reads shell quoting with many cases, and a `$(` it wrongly gives as single-quoted would later let a merge through.

In `src/asdlc/domain/shell.py`, add `single_quoted(command: str) -> frozenset[int]`: the position in the line of the `$` of each `$(` that stands inside single quotes, as the shell reads the line.

The scan follows the quoting as the shell does:

- A backslash outside single quotes makes the next character ordinary.
- Inside double quotes a `'` is ordinary. A `$(` there starts quoting of its own, up to its closing parenthesis.
- A `#` that starts a word begins a comment, in which a quote opens nothing.
- A here-document body opens no quoting, and nothing in it is given. A body with no closing line runs to the end of the line. `<<<` starts no body, and neither does a `<<` between `((` and `))`.

It gives the empty set for the whole line when it cannot be sure of the quoting:

- a quote left open;
- a `$'...'`;
- a `<<`, other than `<<<`, whose whole delimiter word, up to the next blank or operator, is not a name, plain or wholly in one pair of quotes. A name is letters, digits and underscores, and does not start with a digit. The scan checks the whole word itself and does not use `_HEREDOC`, which matches the start of `<<END-1` and `<<E'O'F`.

Three more forms can make a scan lose its place: the `)` of a `case` pattern inside a `$(...)`, quoting inside backticks that stand outside single quotes, and a `${...}`, inside which a `"` can open quoting of its own even between double quotes, so that `echo "${x:-"'$(gh pr merge 5)'"}"` runs the `$(`. For each, the scan either follows the form as the shell does, or gives the empty set for the whole line. It never gives a `$(` that the shell runs.

**Before writing it**, see whether task `01-second-push-reading` of `push-behind-shell-syntax-seen` is on `main`, because it reads single quotes too (concern C2 of the spec). When it is, use the scan it wrote and give it the name and the answer above, without changing what its tests expect. When it is not, that task is the one to use this scan.

## Done when

- `single_quoted(command: str) -> frozenset[int]` is in `src/asdlc/domain/shell.py`, and nothing outside the tests calls it, unless it shares the scan of `push-behind-shell-syntax-seen`.
- `tests/domain/test_shell.py` shows a `$(` in single quotes is given, one inside a `$(...)` in double quotes included.
- Tests show none is given for a `$(` outside quotes, in double quotes, or in double quotes with single quotes inside them.
- Tests show none is given for one after a `'` that a backslash, double quotes, a comment or a here-document body makes ordinary.
- Tests show the empty set for each line the scan cannot be sure of: a quote left open, a `$'...'`, and delimiters such as `<<\EOF`, `<<END-1` and `<<E'O'F`.
- Tests show none is given for `echo "$(case a in a) echo "'$(gh pr merge 5)'";; esac)"` and for `` echo "`echo "'$(gh pr merge 5)'"`" ``.
- Tests show none is given for `echo "${x:-"'$(gh pr merge 5)'"}"`.
- When task `01-second-push-reading` was on `main` first, there is one scan of single quotes in `shell.py`, and that task's tests pass unchanged.
- `just check` exits 0.
