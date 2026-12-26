---
kind: spec
---
# Spec: A push from a branch with no commits is refused in a repository without asdlc

## Requirements

### R1: In a repository that does not use asdlc, `asdlc branch check` with no branch named exits 0 and prints nothing when the current branch has no commits

This is for a repository that has a `main`. A repository does not use asdlc as `guard-leaves-other-repositories-alone.R1` says. The git `pre-push` hook that `asdlc hook new` writes runs this command, so it refuses no push for this reason.

### R2: In a repository that uses asdlc, `asdlc branch check` with no branch named still exits 3 and reports `no branch '<name>'` when the current branch has no commits

The `pre-push` hook therefore refuses the push there, as it does without this work.

### R3: `asdlc branch check <name>` still exits 3 and reports `no branch '<name>'` when the branch named does not exist

In a repository that uses asdlc and in one that does not, also when the name is that of the current branch and it has no commits.

## Design

Today `branch_check` in `src/asdlc/cli.py` takes the current branch when none is named, then exits 3 when `git.has_branch` finds no such branch, whether or not the repository uses asdlc. A branch with no commits is not found. On `main` at 64be351, in a new repository with a `main` and nothing of asdlc, after `git switch --orphan gh-pages`, both `asdlc branch check` and `asdlc branch check gh-pages` printed `Error: no branch 'gh-pages'` and exited 3. The script that `git_hook` in `src/asdlc/presentation/hook.py` writes exits with that status, apart from a status of 4 with no `main`.

- A missing branch is reported when it was named on the command line, or when the repository uses asdlc. Otherwise the command goes on and judges nothing, as it already does in such a repository (R1, R2, R3). `branch_check` has to keep whether a name was given, which it now overwrites with the current branch.
- That decision is a function in `src/asdlc/domain/guard.py`, tested in `tests/domain/test_guard.py`. `tests/test_cli.py` runs the command on a real branch with no commits.
- The hook script is unchanged, so a `pre-push` file already written takes the fix with the new command.
- `_guard_hook`, the hook before `git push`, is unchanged: it returns before it reads the branch in a repository that does not use asdlc.

No requirement in force is ended. R1 is a case that `guard-leaves-other-repositories-alone.R2` already covers and that the code does not meet.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A repository that uses asdlc is judged as now. | R2, and the design reports the missing branch there as before |
| A branch named on the command line that does not exist is still reported. | R3 |

## Open questions from intent

### Q1: Should a repository that uses asdlc also let a push of another branch through while HEAD has no commits?
- answer: carried

The intent's outcome is about a repository that does not use asdlc, and its constraint keeps one that does as now, so this spec changes nothing there. Whether it should change is not decided. It is carried to C1, where it is decided.

## Areas of concern

### C1: An asdlc repository still refuses a push of another branch while HEAD has no commits
- owner: Bruk Habtu

With `HEAD` on a branch with no commits, `git push origin main` is refused with `no branch '<name>'`, although the branch being pushed is not the one the command looked for. R2 keeps this, as the intent's constraint asks.

**Decided 2026-12-25 by an agent in the owner's place:** leave it. A repository that uses asdlc goes on refusing, as R2 says.

Reason: letting the push through would change how such a repository is judged, which the intent rules out.

Not taken: letting the push of another branch through while `HEAD` has no commits.
