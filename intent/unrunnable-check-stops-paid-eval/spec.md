---
kind: spec
---
# Spec: A check that cannot run passes the 'checks already pass' gate to a paid eval run

## Requirements

### R1: A case is refused before any model runs when a command in one of its checks names a program that does not exist

A program does not exist when its name has no slash and `sh`, with the environment a run's checks get, cannot look it up in the untouched copy, or when its name is an absolute path outside that copy with no file at it. A mistyped or missing tool is one. R6 says which names are not judged.

### R2: A program that does not exist is found in every command of every check that R6 does not leave out

This holds for a command that the shell would not reach on the untouched copy, such as the one after `&&` when the command before it fails or the one after `elif`, and for a check after one that fails.

### R3: A case is refused before any model runs when any of its checks does not finish on the untouched copy within the time limit for a check

### R4: The reason for refusing a case under R1 or R3 names the check

### R5: A case whose checks fail on the untouched copy only because the work is not yet done is still run, with the two exceptions this requirement names

This includes a check that invokes, by a path in the copy, a script the run is meant to create, which exits 127 untouched. The exceptions are a case with a check that does not finish untouched, which R3 refuses (C3), and a case whose check names without a slash a program that does not exist until the run installs it, or until the check's own line does so without the word `install`, which R1 refuses (C1).

### R6: A name that cannot be read with certainty from its check's line is never the reason for refusing a case

No name in a line is judged when the line holds any of these:

- outside single quotes, a backtick, `$(`, `${`, `$'` or `((`;
- `[[`, `case`, `for`, `select`, `coproc`, `<(` or `>(`;
- a function definition, `function`, or an array assignment;
- `.`, `source`, `eval`, `export`, `unset`, `alias`, `hash`, or an assignment to `PATH`;
- a quote that is not closed;
- the word `install`, since the line may put there what it then runs;
- `command -v`, `command -V`, `which` or `type`, since the line asks whether a program is there.

In any other line, these are not judged: a word with a slash that is not an absolute path, an absolute path inside the untouched copy, a word that starts with `-` or holds `$` or a pattern character, and, when an option follows a command that runs another (`command`, `env`, `exec`, `nohup`, `sudo`, `time`, `timeout`, `xargs`), everything in that command after the name of the one that runs the other.

## Design

Today `_failing` in `src/asdlc/cli.py` runs a case's checks in order and stops at the first that does not exit 0 or is stopped. `_replay` takes any such answer on the untouched copy to mean that the checks do not pass, and goes on to the run.

**Missing programs, before any check runs.** A new function in `src/asdlc/domain/shell.py` reads one check line and gives the names of the programs it runs, or none when R6 leaves the whole line out. It does not use what `parts` returns, which cannot serve here: `parts` gives an option of `command`, `env`, `time` or `exec` as a program, gives the words after an unquoted `$(...)` or a quoted `;` as programs, takes `elif` for a program, and drops the assignments that R6 has to see. `parts` stays as it is for its other callers.

The new function reads the whole line before it gives any name, so that a construct R6 lists leaves out the commands before it as well as after it. It keeps track of quotes and backslashes, so that a quoted or escaped character never separates commands. It splits at `&&`, `||`, `;`, `&`, `|`, a newline and the parentheses of a subshell. It passes over comments, the bodies of here-documents, redirections, leading assignments and the words `!`, `{`, `}`, `if`, `then`, `elif`, `else`, `fi`, `while`, `until`, `do` and `done`. For a command that runs another it gives that name, so that a missing `timeout` is found, and then, when no option comes between them, the name of the program it runs, which for `timeout` follows the duration.

A new function in `src/asdlc/domain/evals.py` takes a case's check lines and gives the names to look up, each with the check that names it. `src/asdlc/io/evals.py` asks `sh` for each name with `command -v`, in the untouched copy and with the environment the checks get, so that shell builtins and keywords count as found. For an absolute path it says whether there is a file. `domain` turns the answers into the reason for refusal, or nothing.

**Checks that do not finish.** On the untouched copy every check is run, not only those up to the first failure. `copies.run` already says why it stopped a check. Any check it stopped, or could not start, refuses the case. Otherwise the case is refused, as today, when every check exits 0 (measuring-asdlc.R18, which stays in force). On the copy the model ran in, checks are still run up to the first failure.

Running every check untouched takes longer when an early one fails. It costs no money, and the limit stays 1800 seconds for each check.

A refusal made here is recorded and counted as refusals are today: the verdict is `refused`, the cost is nothing, and the case's other runs are skipped.

`src/asdlc/cli.py` changes in `_failing` and `_replay`. `README.md` says which cases are refused. Tests of the decisions go in `tests/domain/test_evals.py` and `tests/domain/test_shell.py`, and tests of whole commands in `tests/test_eval_start.py`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A case whose check fails on the untouched copy because the run has yet to do the work is still run, including a check that invokes a script the run is meant to create (which exits 127 untouched). | Not met for every case. R5 and R6 meet it for the others, including the script at a path in the copy, since no exit status refuses a case. It is not met for a check that does not finish untouched (C3), or for a program named without a slash that the run installs, or that the check's line installs without the word `install` (C1). |

## Open questions from intent

### Q1: How is a check that cannot run told apart from one that fails because the work is not done yet?
- answer: carried

The intent does not say, and the code does not decide it. The design above proposes a rule: look up the programs a check names before running it, and treat a check that does not finish as one that cannot run. The rule is for the owner to accept, in C1, C2 and C3.

## Areas of concern

### C1: The proposed rule may refuse a case whose run would have supplied the program
- owner: asdlc-loop

This is Q1. The proposal is that a program named without a slash must exist before the run, and that the exit status is not used, because 127 is also what a script the run has yet to create gives. A run can create files in its copy but is not expected to add a program to `PATH`. A case could allow a command that installs one, through its `allow` list, and its checks then use it by name. A check line could also install a program and then call it. Under R1 both are refused. That conflicts with the intent's constraint, since such a check fails untouched only because the work is not yet done, and R1 cannot refuse it while the constraint holds for it. The proposal is to accept this exception to the constraint: the person writing the case can have the program installed inside the copy and name it by its path there.

**Decided 2026-12-25 by an agent in the owner's place:** accept the exception for a program the run installs, and for a line that installs one in other words, such as `uv sync` or `npm ci`. R6 now leaves out a line with the word `install`, and a line that asks whether a program is there, so that the commonest such checks and portable fallbacks written with `command -v` are not refused. A fallback written with `||` alone is still judged, and its writer can use `command -v`.

Not taken: the rule as drafted, which refused those lines; and leaving out every line with `||`, which would let `jsut test || exit 1` through.

### C2: Some checks that cannot run whatever the run does are not caught
- owner: asdlc-loop

This is also Q1. The intent asks that a case with a check that could not run whatever the run did is refused, with a mistyped tool as an example. The proposed rule catches a mistyped program that the shell looks up. It does not catch one that another program looks up, as in `uv run jsut test`, or a mistyped argument, as in `just chekc`. In some of these a run could make the check work, by adding the dependency or the recipe, and in others it could not, and the line alone does not say which. It also judges nothing in a line that R6 leaves out, so `test -n "$(jsut)"` and `for f in *; do jsut; done` are not caught. So R1 meets the intent's first outcome only for the names that R6 lets it read. The proposal is to accept that narrower reach, and not to refuse on exit status or on the words of an error message, which would refuse cases the constraint protects.

**Decided 2026-12-25 by an agent in the owner's place:** accept the narrower reach.

Not taken: also refusing on exit status or on the words of an error message.

### C3: A check that does not finish only because the work is not done is refused
- owner: asdlc-loop

This is Q1 too. The intent's second outcome is that a case whose check cannot finish on the untouched copy does not go on to a paid run. Its constraint is that a case whose check fails untouched because the run has yet to do the work is still run. A task that fixes a hang or an endless loop has a check that does both, so both cannot hold for it, and R3 cannot be met together with R5 as the constraint words it. The proposal is to follow the outcome and refuse, which R5 states as an exception. The person writing such a case can bound the check in its own line, such as with `timeout` where the machine has it, so that it ends by itself with a status other than 0 and the case is run.

**Decided 2026-12-25 by an agent in the owner's place:** refuse, as the intent's second outcome asks and R5 excepts. No money is spent, and the person can bound the check in its own line.

Not taken: running a case whose check did not finish untouched.
