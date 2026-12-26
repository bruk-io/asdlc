---
kind: spec
---
# Spec: The merge gate does not see a matching push that moves main

## Requirements

### R1: Without a grant, a push whose refspec is `:` or `+:` is refused

This takes in `git push origin :` and `git push origin +:`, run with a branch other than `main` checked out.

### R2: Without a grant, a push that names no refspec and sets `push.default=matching` with `-c` is refused

This takes in `git -c push.default=matching push`.

### R3: Without a grant, a push that names no refspec and sets with `-c` a push refspec for `origin` that takes in `main` is refused

This takes in `git -c remote.origin.push=refs/heads/*:refs/heads/* push`. The refspec may be `:`, or one whose destination is `main` or every branch.

### R4: A push that names a refspec without `main` is not refused because `-c` sets a matching push

`git -c push.default=matching push origin task/x` and `git -c remote.origin.push=refs/heads/*:refs/heads/* push origin task/x` are not refused: git pushes what the command names.

### R5: A dry run of a matching push is not refused

`git push --dry-run origin :` and `git -c push.default=matching push -n` move nothing.

## Design

The change is to `src/asdlc/domain/merge.py`, and everything it needs is in the command's own words.

- A refspec of `:` or `+:` is taken to move `main`, as `--all` is (R1). Today `_names_main` reads it as an empty destination.
- `act` passes over git's own options with `_after_options` and drops them. It hands the `-c` settings among them to `_push_moves`.
- When a push names no refspec:
  - A `-c remote.origin.push=<refspec>` is judged as though the refspec were named on the command line, when the push names `origin` or names no remote (R3). Each such setting is one refspec.
  - Otherwise, a `-c push.default=matching`, the last `push.default` given, moves `main` (R2).
  - A push with `--tags` pushes no branch for either setting, as today.
- A push that names a refspec is judged by what it names, as today (R4). `--dry-run` and `-n` are read first, as today (R5).
- The section and variable names of a setting are matched in any case, as git matches them.
- The refusal and the grant do not change. The new cases are the act `Act.PUSH`, which `refusal` already refuses without a grant and for a subagent, and lets the main agent do with one.

`tests/domain/test_merge.py` gains the cases of R1 to R5.

This ends no requirement in force. `unaccepted-work-on-main.R2` stands, and this closes gaps in how it is met.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A command that merges nothing, moves no `main` and records no grant is not refused. | R4 and R5. Not met for a matching push run when it has nothing to add to the remote's `main`: see C1 |
| With a grant, the session's main agent can still merge and push to `main`. | The design leaves `refusal` as it is, so `unaccepted-work-on-main.R5` covers the new cases |

## Open questions from intent

### Q1: Is a matching push set in the repository's or the person's git configuration, and run as a plain `git push`, seen by the gate?
- answer: answered

From the code: not as a matching push. The gate reads neither `push.default` nor `remote.<name>.push`. For a push with no refspec, `_push_moves` in `src/asdlc/domain/merge.py` judges one branch: what `push_destination` in `src/asdlc/io/git.py` gets from `git rev-parse --abbrev-ref @{push}`, or else the branch checked out. The other branches a configured matching push or wildcard refspec takes are not looked at. This was read from the code and has not been tried. Whether this work should close that too is C2.

## Areas of concern

### C1: A matching push that would move nothing on `main` is still refused
- owner: asdlc-loop

The intent's outcome says that each of its four commands is refused. Its first constraint says that a command which moves no `main` is not refused. Both cannot hold when the clone has no local `main`, or a local `main` with nothing the remote's lacks: a matching push then leaves the remote's `main` where it was. Telling the cases apart needs the gate to compare branches, and a commit made earlier on the same line would change the answer after it was given.

**Decided 2026-12-25 by an agent in the owner's place:** refuse by what the command asks for, and accept that the first constraint is not met in this case.

Reason: the gate does the same today for `git push origin main` with nothing to push, and a commit earlier on the same line would change a comparison of branches after it was made. The main agent with a grant can still run it.

Not taken: comparing the local `main` with the remote's and letting a matching push with nothing to add through.

### C2: A matching push set in git's configuration files stays unseen
- owner: asdlc-loop

The outcome names four commands, each of which says on the command line that it matches. A repository or a person with `push.default=matching`, or a wildcard or `:` in `remote.<name>.push`, moves `main` with a plain `git push`, and this spec does not refuse it. The same holds for a `-c remote.<name>.push` for a remote other than `origin` when the push names no remote.

**Decided 2026-12-25 by an agent in the owner's place:** leave a matching push set in configuration files out of this work, for an intent of its own.

Reason: the intent's four commands all say on the command line that they match, and seeing the rest means the gate reading git's configuration.

Not taken: adding a requirement for it here.
