---
kind: spec
---
# Spec: An inherited GIT_DIR makes an eval copy commit in the person's repository

## Requirements

### R1: With `GIT_DIR` set in the environment, an eval run leaves the person's branches, index and work tree as they were

This holds `measuring-asdlc.R12`, which stays in force, when the variable is set.

### R2: With `GIT_DIR` set in the environment, the copy an eval run makes is a repository of its own

It has its own `.git`, with no remote and nothing later than the case's starting commit.

### R3: With `GIT_WORK_TREE`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY` or `GIT_COMMON_DIR` set in the environment, an eval run makes the same copy as with it unset

### R4: With `GIT_OBJECT_DIRECTORY` or `GIT_COMMON_DIR` set in the environment, making a copy writes no object into the person's repository

## Design

`src/asdlc/io/evals.py` runs every git command of an eval copy, through `_git` and `file_bytes`. Neither gives git an environment today, so git inherits the variables, and a variable such as `GIT_DIR` wins over `-C <folder>`.

Both would run git with a copy of the environment that leaves out every variable `git rev-parse --local-env-vars` prints. The list is asked of git, not written into the code. It is read in `io`, so no layer rule changes, and `src/asdlc/cli.py` and `domain` do not change. The person's own environment is not changed.

This covers `make_copy`, both its commands in the copy and its `ls-files` in the person's repository, and also `file_bytes`, `ignores` and `ignored`.

The programs a run starts in a copy, `claude` and the case's checks, already get only the variables `environment` in `src/asdlc/domain/evals.py` passes on, which include no `GIT_` variable.

The proof is a test in `tests/io/test_eval_runs.py` on a real repository, since what is checked is git's own behaviour: each variable is set to the person's repository, a copy is made, and the person's repository and the copy are compared with what they are without it.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| An eval run changes nothing in the person's checkout and pushes nothing. | R1 and R4 for the variables tried. Nothing in the design pushes. The git commands outside the copy are in C1. |
| A copy still has no remote and holds nothing later than the case's starting commit. | R2 and R3: the steps that make the copy are unchanged, only the environment they run in. |

## Open questions from intent

### Q1: Which other git variables inherited from the environment, such as `GIT_WORK_TREE` or `GIT_INDEX_FILE`, have the same effect? Only `GIT_DIR` was tried.
- answer: answered

From the code: `make_copy` was run at commit 2d8aff2, with git 2.56.0, in a throwaway repository, with one variable at a time set to an absolute path of that repository. None of the others moved `main` or changed the index or the work tree, but each went wrong in its own way:

- `GIT_WORK_TREE`: no copy was made.
- `GIT_INDEX_FILE`: no copy was made; the folder was left with a `.git` and no files.
- `GIT_OBJECT_DIRECTORY` and `GIT_COMMON_DIR`: success was reported, the person's repository gained a dangling commit, and the copy's history could not be read without the variable.

The other variables that `git rev-parse --local-env-vars` prints were not tried, nor were relative paths.

### Q2: Do other `asdlc` commands go wrong with these variables set? Only the eval copy was tried.
- answer: carried

The code shows that they can: the calls in `src/asdlc/io/git.py` inherit the environment too. In a trial with `GIT_DIR` naming a second repository, `current_branch` of the first gave the second's branch. No whole command was tried, and the intent's outcomes cover eval runs only. See C1.

## Areas of concern

### C1: Git commands outside the copy still follow the inherited variables
- owner: asdlc-loop

This design changes `src/asdlc/io/evals.py` alone. `asdlc eval start` also uses `src/asdlc/io/git.py`: to find the repository, to read the `asdlc.claude` setting that names the program it runs, and to read the commit of a plugin's checkout that it records. With `GIT_DIR` naming another repository, the last two would read that one. Other commands in the same file create branches, commit and push. I propose keeping this spec to the eval copy, as the intent's outcomes do, and capturing the other commands as an intent of their own.

### C2: Leaving the variables out also drops settings given with `git -c`
- owner: asdlc-loop

The list git prints includes `GIT_CONFIG_PARAMETERS` and `GIT_CONFIG_COUNT`, which carry configuration from the command line or the environment into git. The git commands of a copy would no longer see it. A person who relies on one of them for git to read their repository at all would find that an eval run refuses its case. I propose accepting that, so that the copy does not depend on what a shell exported.
