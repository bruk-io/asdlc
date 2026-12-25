---
kind: plan
---
# Plan: A check that cannot run passes the 'checks already pass' gate to a paid eval run

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/domain/evals.py
- src/asdlc/io/evals.py
- src/asdlc/cli.py
- README.md
- tests/domain/test_shell.py
- tests/domain/test_evals.py
- tests/io/test_eval_runs.py
- tests/test_eval_start.py

## Order of work

### Step 1: Read the names of the programs a check line runs

Groundwork for step 2. Add `programs(line: str) -> tuple[str, ...]` to `src/asdlc/domain/shell.py`: the name of every program the line runs, in order, or an empty tuple when the whole line is left out. Leave `parts`, `push_folder` and their helpers as they are. `parts` cannot serve: it gives options of `command`, `env`, `time` and `exec` as programs, gives words after `$(...)` or a quoted `;` as programs, takes `elif` for a program and drops the assignments this reader has to see. `_as_read` cannot serve either: it keeps the whole body after a delimiter such as `<<\EOF`, `<<'END-1'` or `<<"END.TXT"`, and it ends a plain `<<EOF` body at an indented `  EOF` line, which `sh` does not, so lines of a body would be read as commands. It stays as it is, because what `parts` answers must not change: the merge gate reads it. `_commands` cannot serve, since what it returns no longer says whether a `;` was quoted.

The new function drops comments and backslash line breaks, and skips here-document bodies, itself. It takes a delimiter as `sh` does, whatever characters it holds and however it is quoted or escaped. A body ends only at a line that is the delimiter and nothing else, after leading tabs alone for `<<-`, and one that is never closed runs to the end. Where the delimiter is neither quoted nor escaped, a backslash line break in the body joins the two lines before they are compared with it. `<<<` is a redirection, not a here-document.

The function reads the whole line before it gives any name. It tracks single quotes, double quotes and backslashes, so that a quoted or escaped character never separates commands. It splits at `&&`, `||`, `;`, `&`, `|`, a newline and the parentheses of a subshell. It passes over redirections (with their descriptor and target), leading assignments and the words `!`, `{`, `}`, `if`, `then`, `elif`, `else`, `fi`, `while`, `until`, `do` and `done`.

It gives nothing for the whole line when the line holds any of these:

- outside single quotes, a backtick, `$(`, `${`, `$'` or `((`;
- `[[`, `case`, `for`, `select`, `coproc`, `<(` or `>(`;
- a function definition, `function`, or an array assignment;
- `.`, `source`, `eval`, `export`, `unset`, `alias`, `hash`, or an assignment to `PATH`;
- a quote that is not closed;
- the word `install`;
- `command -v`, `command -V`, `which` or `type`.

The word `install` counts wherever it is a whole word of the line. The other words in that list count where they name a command, also behind a command that runs another, so that `find . -name x` is still read.

For `command`, `env`, `exec`, `nohup`, `sudo`, `time`, `timeout` and `xargs` it gives that name, and then, when no option follows it, the name of the program it runs: after the duration for `timeout`, and after any assignments for `env`. When an option follows it, nothing after the outer name is given from that command.

Tests in `tests/domain/test_shell.py`: one for each separator and each passed-over word, one for each item of the list above with a command before and after it, and the wrapper cases with and without an option. For here-documents, a command before and after a body for each of `<<\EOF`, `<<'END-1'`, `<<"END.TXT"`, `<<-EOF` closed by a line indented with a tab, a plain `<<EOF` body that holds an indented `  EOF` line, and one with a backslash line break before an `EOF` line, showing that no line of a body is given as a program.

### Step 2: Refuse a case whose check names a program that does not exist
- delivers: R1, R2, R4, R6

In `src/asdlc/domain/evals.py`, add two pure functions.

- The first takes `case.checks` and the path of the untouched copy and gives each name to look up with the check that names it, from `shell.programs` on every line. It drops a word that has a slash and is not an absolute path, an absolute path inside the copy (compared after normalising `..`), and a word that starts with `-` or holds `$` or a pattern character.
- The second takes those pairs and the names that were found, and gives the reason for refusal, or nothing. The reason names the check line and the missing program.

In `src/asdlc/io/evals.py`, add a function that takes the names, a folder and an environment, and gives those that are there. For a name with no slash it runs `sh -c 'command -v "$1"' sh <name>` through `run`, in that folder and with that environment, so that builtins and keywords count as found. For an absolute path it says whether a file is there. It decides nothing.

In `_replay` in `src/asdlc/cli.py`, call the three after the grading files are written to the untouched copy and before any check runs, and return `refused(reason)` when there is a reason. The verdict is then `refused` at no cost, and the case's other runs are skipped, as `eval_start` does today.

In `README.md`, in the paragraph that begins "`asdlc eval start` costs money", say that such a case is refused, that a line holding one of the constructs of step 1 is not judged, that a fallback can be written with `command -v`, and that a program the run installs is named by its path in the copy (C1).

Tests: the two decisions in `tests/domain/test_evals.py`; the lookup on a real `sh` in `tests/io/test_eval_runs.py`; in `tests/test_eval_start.py`, one whole command with a check such as `jsut test`, showing `refused`, the check in the reason, and that neither a check nor the stand-in `claude` ran.

### Step 3: Run every check untouched and refuse one that does not finish
- delivers: R3, R4, R5

In `_replay` in `src/asdlc/cli.py`, replace the call of `_failing` on the untouched copy with one that runs every line of `case.checks` with `copies.run` and `_CHECK_SECONDS`, and keeps for each the line, the exit status, why it was stopped and the end of its output. `_failing` stays for the copy the model ran in, where checks still run up to the first failure.

Add to `src/asdlc/domain/evals.py` a function that takes those results and gives the reason for refusal, or nothing: first, a check that was stopped or could not be started, named in the reason; otherwise, when every check exited 0, "the checks already pass on the untouched copy", as today (`measuring-asdlc.R18`). Any other exit status, 127 included, is not a reason.

In `README.md`, in the same paragraph, say that a check that does not finish untouched refuses the case, and that a check can bound itself in its own line, such as with `timeout` where the machine has it (C3).

Tests: the decision in `tests/domain/test_evals.py`, with a stopped check after a failing one, a check that could not start, all passing, and a status of 127 that is run. In `tests/test_eval_start.py`, a case whose first check fails and whose second outlasts a `_CHECK_SECONDS` made small with `monkeypatch`, and a case whose check invokes `./made.sh`, which the stand-in creates, and which is run and passes. The `replay` fixture's `made` writes one check today, so give it a way to write more.

## Risks

- Step 1 is the riskiest. A name read wrongly refuses a case that should run. Where the reader is unsure it has to give nothing.
- The list of left-out constructs does not say for every word where in a line it counts. Step 1 reads `install` as any whole word and the others as command names. Read the other way, `find . -name x` would not be judged at all.
- C1: a program the run installs, or that a line installs without the word `install` (`uv sync`, `npm ci`), is refused though the work is only not done yet. The spec records this as accepted.
- C2: a mistyped name that another program looks up (`uv run jsut test`), a mistyped argument, and any name in a left-out line are not caught, so the paid run still goes ahead for them.
- C3: a case that fixes a hang is refused unless its check bounds itself. Running every check untouched also takes longer, up to 1800 seconds for each, though it costs no money.
- The lookup runs on the machine as it is. A case that is run on a machine without one of its tools is now refused there.
- The open pull request for the plan of `push-behind-shell-syntax-seen` is in the same area. If its work changes `src/asdlc/domain/shell.py` first, step 1 is written beside what is there then.

## Proof

- R1: in `tests/test_eval_start.py`, a check `jsut test` gives `refused` and the stand-in `claude` never runs; in `tests/domain/test_evals.py`, a missing absolute path outside the copy is refused and one inside it is not.
- R2: in `tests/domain/test_shell.py`, the names after `&&`, after `||` and after `elif` are given; in `tests/domain/test_evals.py`, a missing program in a second check is found.
- R3: the test in `tests/test_eval_start.py` with a check that outlasts the limit after one that fails gives `refused` with no run.
- R4: the tests of the reasons in `tests/domain/test_evals.py` show the check line in each.
- R5: in `tests/test_eval_start.py`, the case with `./made.sh` is run and passes, and the existing `test_a_run_that_does_not_fails` still gives `failed`; in `tests/domain/test_evals.py`, a status of 127 is not a reason.
- R6: in `tests/domain/test_shell.py`, a line for each item of the left-out list gives nothing; in `tests/domain/test_evals.py`, each kind of dropped word is not looked up.
- All of it: `just check` exits 0.
