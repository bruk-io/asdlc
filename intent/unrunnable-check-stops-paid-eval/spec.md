---
kind: spec
---
# Spec: A check that cannot run passes the 'checks already pass' gate to a paid eval run

## Requirements

### R1: A case is refused before any model runs when a command in one of its checks names a program that does not exist

A program does not exist when its name has no slash and `sh`, with the environment a run's checks get, cannot look it up in the untouched copy, or when its name is an absolute path outside that copy with no file at it. A mistyped or missing tool is one.

### R2: A program that does not exist is found in every command of every check

This holds for a command that the shell would not reach on the untouched copy, such as the one after `&&` when the command before it fails, and for a check after one that fails. The exception is a program the line may itself define or make available (R5).

### R3: A case is refused before any model runs when any of its checks does not finish on the untouched copy within the time limit for a check

### R4: The reason for refusing a case under R1 or R3 names the check

### R5: A case whose checks fail on the untouched copy only because the work is not yet done is still run

This includes a check that invokes, by a path in the copy, a script the run is meant to create, which exits 127 untouched. It also includes a check whose line may itself define or make available the program it names, as a shell function does.

## Design

Today `_failing` in `src/asdlc/cli.py` runs a case's checks in order and stops at the first that does not exit 0 or is stopped. `_replay` takes any such answer on the untouched copy to mean that the checks do not pass, and goes on to the run.

**Missing programs, before any check runs.** A new function in `src/asdlc/domain/evals.py` takes a case's check lines and gives the programs that must already exist, each with the check that names it. It reads each line with `parts` from `src/asdlc/domain/shell.py`, which gives every command of a line whether or not the shell would reach it. `parts` drops words that come before the command they run, such as `timeout` and `env`, so it is changed to give those names as well: a missing `timeout` also leaves a check unable to run.

The function leaves out what it cannot be sure of, so that R5 holds:

- a word with a slash, unless it is an absolute path;
- a word the shell expands, holding `$`, a backtick or a pattern character;
- every command after one that can change what a name means: `.`, `source`, `eval`, `export`, `alias`, `hash`, an assignment to `PATH`, a function definition or a `case`.

`src/asdlc/io/evals.py` asks `sh` for each name with `command -v`, in the untouched copy and with the environment the checks get, so that shell builtins and keywords count as found. For an absolute path it says whether there is a file. `domain` turns the answers into the reason for refusal, or nothing. An absolute path inside the untouched copy is not judged.

**Checks that do not finish.** On the untouched copy every check is run, not only those up to the first failure. `copies.run` already says why it stopped a check. Any check it stopped, or could not start, refuses the case. Otherwise the case is refused, as today, when every check exits 0 (measuring-asdlc.R18, which stays in force). On the copy the model ran in, checks are still run up to the first failure.

Running every check untouched takes longer when an early one fails. It costs no money, and the limit stays 1800 seconds for each check.

A refusal made here is recorded and counted as refusals are today: the verdict is `refused`, the cost is nothing, and the case's other runs are skipped.

`src/asdlc/cli.py` changes in `_failing` and `_replay`. `README.md` says which cases are refused. Tests of the decisions go in `tests/domain/test_evals.py` and `tests/domain/test_shell.py`, and tests of whole commands in `tests/test_eval_start.py`.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A case whose check fails on the untouched copy because the run has yet to do the work is still run, including a check that invokes a script the run is meant to create (which exits 127 untouched). | R5: only a name the shell looks up, or an absolute path outside the copy, can be judged missing, and an exit status is never what refuses a case. A case that needs a program the run itself installs is raised in C1. |

## Open questions from intent

### Q1: How is a check that cannot run told apart from one that fails because the work is not done yet?
- answer: carried

The intent does not say, and the code does not decide it. The design above proposes a rule: look up the programs a check names before running it, and treat a check that does not finish as one that cannot run. The rule is for the owner to accept, in C1 and C2.

## Areas of concern

### C1: The proposed rule may refuse a case whose run would have supplied the program
- owner: asdlc-loop

This is Q1. The proposal is that a program named without a slash must exist before the run, and that the exit status is not used, because 127 is also what a script the run has yet to create gives. A run can create files in its copy but is not expected to add a program to `PATH`. A case could allow a command that installs one, through its `allow` list, and its checks then use it by name. Under R1 that case is refused, which goes against the intent's constraint. The proposal is to accept this: the person writing the case can have it installed inside the copy and name it by its path there.

### C2: Some checks that cannot run whatever the run does are not caught
- owner: asdlc-loop

This is also Q1. The intent asks that a case with a check that could not run whatever the run did is refused, with a mistyped tool as an example. The proposed rule catches a mistyped program that the shell looks up. It does not catch one that another program looks up, as in `uv run jsut test`, or a mistyped argument, as in `just chekc`. In some of these a run could make the check work, by adding the dependency or the recipe, and in others it could not, and the line alone does not say which. It also judges nothing in a line after a command such as `source`. So R1 meets the intent's first outcome for programs the shell looks up only. The proposal is to accept that narrower reach, and not to refuse on exit status or on the words of an error message, which would refuse cases the constraint protects.
