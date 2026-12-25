---
kind: spec
---
# Spec: A push after a cd is judged in the checkout it pushes from

## Requirements

### R1: A push after a `cd` is judged in the checkout at the folder the `cd` leads to

`cd <clone> && git push`, and the same with `;` or a new line between them. A relative folder is taken from the folder before it, `~` is the home folder, a `cd` with no folder goes home, and `git -C` adds to what `cd` led to.

### R2: A `cd` that ends with its subshell does not move a later push

A `cd` inside parentheses, in a pipeline or in a background job. A push inside the same parentheses is judged where the `cd` led.

### R3: When one line that changes folder pushes more than once, every push is judged

The line is refused when the guard denies any of them.

### R4: A push whose folder cannot be worked out is refused

The folder cannot be worked out when it is written with a variable or a command substitution, when it is `cd -`, when `pushd` or `popd` set it, or when no folder of that name exists as the hook runs. The same holds for the folder of `git -C`. A later `cd` to an absolute path is worked out again.

### R5: That refusal says the folder could not be worked out and how to push so that it can

It names the folder as the line wrote it, and asks for the push as a command of its own, `git -C <absolute path> push`.

### R6: A push on a line with no `cd`, `pushd`, `popd` or `git -C` is judged as now

Whether it is judged at all, the checkout it is judged in and the verdict are what they are today.

## Design

The hook's `if` filters in `plugins/asdlc/hooks/hooks.json` stay. Claude Code's documentation says `if` is checked against each subcommand, so `cd x && git push` already starts the guard.

- `src/asdlc/domain/shell.py` gains a function that gives, for a line, the folder of each push it holds, or says that one cannot be worked out. It has two cases.
  - A line with no `cd`, `pushd`, `popd` or `git -C` is answered by `push_folder`, unchanged (R6).
  - Any other line is read with `parts`, which already follows `cd`, `git -C` and parentheses, and gives every push (R1, R3). `parts` changes to keep a `cd` in a pipeline or a background job from moving what follows (R2), to take a `cd` with no folder as home (R1), and to mark a folder it cannot work out (R4).
- `parts` is also what the merge gate reads (`src/asdlc/domain/merge.py`), so the gate gets the same corrections to where a command runs.
- `src/asdlc/cli.py`: the guard hook reads each folder, treats one that is not there as not worked out (R4), and judges each of the others as it judges one now: the branch checked out there, against that repository's main. A folder in no repository, or in one with no main, is let through as now.
- `src/asdlc/presentation/hook.py` words the refusal of R5 (new function).
- `tests/domain/test_shell.py` covers the reading, and `tests/test_cli.py` one `cd` into a second checkout and one refusal.

No requirement in force is ended.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push from the session's own folder is judged as now. | Not met for every line. R6 meets it for a line with no `cd`, `pushd`, `popd` or `git -C`. On a line with one of them, some pushes from the session's own folder are judged or refused differently from now (C5) |

## Open questions from intent

### Q1: When the folder cannot be worked out, should the push be refused?
- answer: answered

From the intent: its proposed outcome is that a push that changes folder first "is judged on what it pushes, or is refused with the reason". So it is refused (R4, R5). Where this meets a requirement in force is C1.

## Areas of concern

### C1: A refused push may be from a repository that does not use asdlc
- owner: Bruk Habtu

`unaccepted-work-on-main.R12` says that in a repository with no `intent/` on its `main`, nothing is refused. The intent says a push that cannot be judged is refused. When the folder cannot be worked out, which repository is pushing is not known, so `cd "$DIR" && git push` into a repository without asdlc is refused by R4. Refusing only when the session's own checkout uses asdlc would let the same line push an asdlc clone unjudged from any other session. Proposed: keep R4, and read R12 as covering a repository that is known.

### C2: R4 refuses lines that run today
- owner: Bruk Habtu

`git clone <url> d && cd d && git push` and `cd "$DIR/repo" && git push` are refused, because the folder is not there, or not written out, when the hook runs. Agents write both. Proposed: accept it, since R5 says what to run instead.

### C3: The guard judges the branch checked out, which may not be what is pushed
- owner: Bruk Habtu

The outcome says "judged on what it pushes". The guard judges the branch checked out in the folder when the hook runs. `cd x && git switch spec/a && git push`, and `cd x && git push origin spec/a` from another branch, are judged on the wrong branch. The same is true today of a push from the session's own folder, which the constraint says is judged as now. Proposed: leave it out of this spec and take it as an intent of its own.

### C4: Some ways of changing where a push runs are not read
- owner: Bruk Habtu

`env -C`, `git --git-dir` or `--work-tree`, `bash -c`, an alias, a function or a script can push from a folder the reading does not see, and `cd x || git push` pushes only when the `cd` failed, but is read as pushing from `x`. So the outcome does not hold for these. The documentation also does not say that `if` looks inside parentheses, so `(cd x && git push)` may not start the guard at all. Proposed: accept the first as the limit of reading a command, and have the plan's first step try the parentheses.

### C5: The constraint is not met for every push from the session's own folder
- owner: Bruk Habtu

`push_folder` does not see `env git push` or `(git push)`, and it judges only the first push it does see. On a line with no `cd`, `pushd`, `popd` or `git -C` this stays so (R6). Any other line is read with `parts`, which sees every push (R3). So `(cd x && ls); env git push`, `(cd x && ls); (git push)` and `git -C <other> log; env git push` are not judged today and will be, in the session's own folder. So will the second push of `git -C <other> push; git push`. Each can then be refused. A push after `pushd x; popd` runs from the session's own folder and is refused by R4.

Proposed: accept this for lines that change folder, and keep R6 for the rest, at the price of two readings of a command in the code. To meet the constraint in full, R3 and R4 have to be narrowed and the design has to keep today's reading for pushes from the session's own folder on every line. To have one reading, the constraint has to allow `env git push` and `(git push)` to be judged on any line.

### C6: With a failed install, a push after a `cd` is still judged by the session's folder
- owner: Bruk Habtu

`plugins/asdlc/scripts/run-gate` refuses a push when the command cannot run, and only when the session's own folder is in a repository that uses asdlc. From any other folder, `cd <asdlc clone> && git push` goes through. It is not judged and no reason is given to Claude as a refusal. Proposed: leave the script as it is, since it cannot read a command line, and accept the gap.
