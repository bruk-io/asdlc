---
kind: spec
---
# Spec: task start --resume discards an unpushed local merge commit that carries work

## Requirements

### R1: `task start --resume` keeps a local task branch that holds a merge commit the remote's `main` lacks

The checkout ends on the task's branch with every commit the local branch had still on it, so work committed in a merge commit is not lost. When the remote's branch for the task has a commit the local one lacks, it is merged in, as building-a-task.R8 says for any branch that is kept.

### R2: `task start --resume` still puts a local branch that holds no merge commit and at most the start commit at the remote's commit

The commits counted are those the remote's `main` lacks. Such a branch is what a start that was cut short leaves.

## Design

The fault is in what a resume counts. `read_start` in `src/asdlc/cli.py` fills `Found.left` from `git.commits`, and `commits` in `src/asdlc/io/git.py` lists a range with `--no-merges`. So `leftover` in `src/asdlc/domain/build.py` does not see a merge commit. A branch that holds the start commit and a merge reads as a leftover, and `_carry_on` puts it at the remote's commit with `git.switch_from_remote`.

- `src/asdlc/io/git.py` gains a function that says whether a range holds a merge commit.
- `Found` in `src/asdlc/domain/build.py` gains a field, filled by `read_start`, that says whether the local branch holds a merge commit the remote's `main` lacks.
- `resume` does not replace a branch for which the field is true. `_carry_on` then switches to it as it does to any branch with work on it.
- `git.commits` is left as it is. `task stop` reads it too, and building-a-task.R18 and R19 pass merge commits over.

Any such merge commit keeps the branch, whether or not it changes a file of its own. Keeping a branch loses nothing, a start makes no merge, and nothing then has to judge what a merge commit holds.

The proof is a unit test of the decision in `tests/domain`, a test of the new read on a real repository in `tests/io`, and a test in `tests/test_task_start.py` that resumes over a merge commit with a file added to it.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A local branch left by a start that was cut short can still be resumed. | R2. A start makes no merge commit, so its leftover is replaced as before |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: `task start` without `--resume` also does not see the merge commit
- owner: asdlc-loop

building-a-task.R5 says a start uses a local branch again when it holds at most a start commit, and otherwise refuses and names it. `start` asks `leftover` the same question, so it uses a branch that holds a merge commit with work again. From the code, it does not replace the branch, so no work is lost, but the merge commit is pushed with the start. The intent's outcome covers only `--resume`, so this spec leaves `start` as it is. The proposal is to take it as an intent of its own, or to widen this one so that `start` refuses such a branch too.

Decided 2026-12-25 by an agent in the owner's place: keep this spec to `--resume`, as the intent does. `start` loses no work, and its not refusing such a branch is a gap against `building-a-task.R5` that is there today. It is to be taken as an intent of its own, which is not captured yet. Option not taken: widen this spec so that `start` refuses such a branch.
