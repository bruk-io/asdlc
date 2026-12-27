---
kind: task
step: 2
delivers: [R1, R2, R4, R6]
depends: [01-read-program-names]
size: 3
---
# Task: Refuse a case whose check names a program that does not exist

## What to build

Step 2 of the plan: `asdlc eval start` refuses a case, before any model runs, when a command in one of its checks names a program that does not exist. It uses `shell.programs` from task 01 (`src/asdlc/domain/shell.py`), which gives the programs a line runs, or nothing for a line it cannot read with certainty.

In `src/asdlc/domain/evals.py`, add two pure functions:

- the first takes `case.checks` and the path of the untouched copy, and gives each name to look up with the check that names it, from `shell.programs` on every line. It drops a word that has a slash and is not an absolute path, an absolute path inside the copy (compared after normalising `..`), and a word that starts with `-` or holds `$` or a pattern character;
- the second takes those pairs and the names that were found, and gives the reason for refusal, or nothing. The reason names the check line and the missing program.

In `src/asdlc/io/evals.py`, add a function that takes the names, a folder and an environment, and gives those that are there. For a name with no slash it runs `sh -c 'command -v "$1"' sh <name>` through `run`, in that folder and with that environment, so that builtins and keywords count as found. For an absolute path it says whether a file is there. It decides nothing.

In `_replay` in `src/asdlc/cli.py`, call the three after the grading files are written to the untouched copy and before any check runs, and return `refused(reason)` when there is a reason. `eval_start` already records such a verdict at no cost and skips the case's other runs.

In `README.md`, in the paragraph that begins "`asdlc eval start` costs money", say that such a case is refused, that a line holding one of the constructs `shell.programs` leaves out is not judged, that a fallback can be written with `command -v`, and that a program the run installs is named by its path in the copy (C1 in the spec).

The spec accepts that a program the run installs, or that a line installs without the word `install`, is refused (C1), and that a name another program looks up, such as in `uv run jsut test`, is not caught (C2). Do not widen or narrow either.

## Done when

- A case with a check such as `jsut test` gives `refused` at no cost, with the check in the reason, and neither a check nor the stand-in `claude` runs: a test of the whole command in `tests/test_eval_start.py` shows it.
- A missing program in a second check, or after `&&`, `||` or `elif`, refuses the case.
- `tests/domain/test_evals.py` shows that each kind of dropped word is not looked up, that a missing absolute path outside the copy is refused and one inside it is not, and that the reason holds the check line.
- `tests/io/test_eval_runs.py` runs the lookup on a real `sh`, including a builtin.
- `README.md` says what this task's "What to build" lists.
- `just check` exits 0.
