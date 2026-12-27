---
kind: task
step: 1
delivers: []
size: 5
---
# Task: Read the names of the programs a check line runs

## What to build

Step 1 of the plan, groundwork for refusing a case whose check names a program that does not exist. Add `programs(line: str) -> tuple[str, ...]` to `src/asdlc/domain/shell.py`: the name of every program the line runs, in order, or an empty tuple when the whole line is left out. Nothing calls it yet. It is a 5 because it is a reader of shell syntax with many cases, and a name read wrongly would later refuse a case that should run. Where it is unsure it gives nothing.

Leave `parts`, `push_folder` and their helpers as they are: the push guard and the merge gate depend on what they answer. None of `parts`, `_as_read` or `_commands` can serve. `parts` gives options of `command`, `env`, `time` and `exec` as programs, gives words after `$(...)` or a quoted `;` as programs, takes `elif` for a program and drops assignments. `_as_read` keeps the whole body after a delimiter such as `<<\EOF`, `<<'END-1'` or `<<"END.TXT"`, and ends a plain `<<EOF` body at an indented `  EOF` line, which `sh` does not. What `_commands` returns no longer says whether a `;` was quoted.

The new function:

- drops comments and backslash line breaks, and skips here-document bodies, itself. It takes a delimiter as `sh` does, whatever characters it holds and however it is quoted or escaped. A body ends only at a line that is the delimiter and nothing else, after leading tabs alone for `<<-`, and one that is never closed runs to the end. Where the delimiter is neither quoted nor escaped, a backslash line break in the body joins the two lines before they are compared with it. `<<<` is a redirection, not a here-document;
- reads the whole line before it gives any name. It tracks single quotes, double quotes and backslashes, so that a quoted or escaped character never separates commands;
- splits at `&&`, `||`, `;`, `&`, `|`, a newline and the parentheses of a subshell;
- passes over redirections (with their descriptor and target), leading assignments and the words `!`, `{`, `}`, `if`, `then`, `elif`, `else`, `fi`, `while`, `until`, `do` and `done`.

It gives nothing for the whole line when the line holds any of these:

- outside single quotes, a backtick, `$(`, `${`, `$'` or `((`;
- `[[`, `case`, `for`, `select`, `coproc`, `<(` or `>(`;
- a function definition, `function`, or an array assignment;
- `.`, `source`, `eval`, `export`, `unset`, `alias`, `hash`, or an assignment to `PATH`;
- a quote that is not closed;
- the word `install`;
- `command -v`, `command -V`, `which` or `type`.

`install` counts wherever it is a whole word of the line. The other words in that list count where they name a command, also behind a command that runs another, so that `find . -name x` is still read.

For `command`, `env`, `exec`, `nohup`, `sudo`, `time`, `timeout` and `xargs` it gives that name, and then, when no option follows it, the name of the program it runs: after the duration for `timeout`, and after any assignments for `env`. When an option follows it, nothing after the outer name is given from that command.

Words with a slash, `$` or a pattern character are given as read: task 02 decides which names are looked up.

## Done when

- `shell.programs` exists in `src/asdlc/domain/shell.py`, and `parts`, `push_folder` and their helpers are unchanged.
- `tests/domain/test_shell.py` has a test for each separator and each passed-over word.
- It has, for each item of the left-out list, a line with a command before and after the item that gives nothing.
- It has each wrapper with and without an option.
- It has a command before and after a here-document body for each of `<<\EOF`, `<<'END-1'`, `<<"END.TXT"`, `<<-EOF` closed by a line indented with a tab, a plain `<<EOF` body that holds an indented `  EOF` line, and one with a backslash line break before an `EOF` line, showing that no line of a body is given as a program.
- `just check` exits 0.
