---
kind: spec
---
# Spec: The push guard judges the checked-out branch, not the refs being pushed

## Requirements

### R1: The hook before Claude's push judges every branch the push sends

Whichever branch is checked out, and also on a detached HEAD. The push is refused when the guard denies any branch it sends, and the refusal names the branch and the files. Each branch is judged on the files it changed since it left `main`.

### R2: The hook before Claude's push does not refuse a push that only deletes refs or sends tags for what the checked-out branch holds

Such as `git push origin --delete old`, `git push origin :old` and `git push origin v1`.

### R3: The git `pre-push` hook judges every branch the push sends

As R1, for the hook file that `asdlc hook new pre-push` writes. The branches are the ones git names to the hook.

### R4: The git `pre-push` hook does not refuse a push that only deletes refs or sends tags for what the checked-out branch holds

This holds on a detached HEAD too.

### R5: This work changes nothing about how a push that sends only the checked-out branch, to the same name, is judged

Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it, in both hooks.

## Design

What the code does today, read on `main`: `_guard_hook` in `src/asdlc/cli.py` judges `git.current_branch(root)` on the diff of `HEAD`, whatever the push names. The script that `git_hook` in `src/asdlc/presentation/hook.py` writes runs `asdlc branch check` with no branch, and reads nothing of what git gives it.

Which name a branch is judged under when the two names differ, whether a tag's commits are judged, and what happens when a line does not say what it sends are the owner's to decide (C1, C2, C3).

- Both hooks come to one decision. A function in `src/asdlc/domain/guard.py` takes what a push sends, one record for each ref with what is sent and where it goes, and says which are judged and under which branch name. A deletion and a tag are not judged (R2, R4, and C2 for a tag's commits). Each of the rest goes to `guard`, which is unchanged.
- `git.changed_since` in `src/asdlc/io/git.py` already takes the branch or commit to compare, so each ref is judged on its own commits, not on `HEAD` (R1, R3).
- `src/asdlc/domain/shell.py` gains a function that reads the refs from the words of a `git push`: refspecs, `--delete`, `--tags`, `--all`, `--branches`, `--mirror` and `--dry-run`. `_push_moves` in `src/asdlc/domain/merge.py` already reads most of these for the merge gate, and the two should share the reading of options.
- What the words do not say comes from git, through new reads in `src/asdlc/io/git.py`: whether a name is a branch or a tag, the local branches for `--all`, `--branches` and `--mirror`, and, for a push with no refspec, `push.default` and `remote.<name>.push`.
- The git hook's script runs `asdlc hook run pre-push` in place of `asdlc branch check`. That hook reads the lines git writes to the script's standard input, each with the local ref, its commit, the remote ref and the remote's commit; a deletion has a commit of all zeros. `src/asdlc/io/hook.py` reads them, `src/asdlc/cli.py` decides through the function above, and `src/asdlc/presentation/text.py` words what is refused. It lets the push through where the repository has no `main` or does not use asdlc, as the script does today.
- `asdlc branch check`, run by a person or by CI, is unchanged.
- `src/asdlc/presentation/hook.py` names each denied branch in the refusal (R1).
- `tests/domain/test_guard.py` and `tests/domain/test_shell.py` cover which refs are judged. `tests/io/test_git.py` covers the new reads, and `tests/test_cli.py` one push through each hook from another branch, from a detached HEAD, of a deletion and of a tag.
- `README.md` says that the guard judges what is pushed.

No requirement in force is ended.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push of the checked-out branch is judged as now. | R5 meets it for a push to the same name. For a push of the checked-out branch to another name it depends on C1 |

## Open questions from intent

### Q1: Under which branch name is a push judged when it sends one branch to another name?
- answer: carried

The intent does not say. In the code, CI runs `asdlc branch check "$GITHUB_HEAD_REF"`, so a pull request is judged under the name on the remote, but nothing says a push is to be judged the same way. Carried to C1.

### Q2: Should a tag that carries commits not on main be judged?
- answer: carried

Neither the intent nor the code says. Carried to C2.

## Areas of concern

### C1: The name a branch is judged under, when it is sent to another name
- owner: Bruk Habtu

By the name on the remote, `git push origin work:spec/a` from `work` is judged as `spec/a`, which differs from now, although it is a push of the checked-out branch, which the constraint says is judged as now. By the local name, the constraint holds, but the hook and the pull request's check can disagree, and `git push origin HEAD:spec/a` from a detached HEAD has no local name.

A destination of `main` needs its own answer. Judged as `main`, `git push origin spec/a:main` is denied for its document, where `unaccepted-work-on-main.R5` says a session with a grant can push to `main`.

Proposed: judge by the name on the remote, as CI does, and read the constraint as a push to the same name; for a destination of `main`, judge under the name of the branch sent.

### C2: A tag can carry commits that no branch check has seen
- owner: Bruk Habtu

`git push origin v1` sends every commit the tag holds that the remote lacks. The proposed outcome only says that such a push is not refused for what the checked-out branch holds.

Proposed: do not judge a tag. It moves no branch and no pull request is made of it.

### C3: A line does not always say what the push sends
- owner: Bruk Habtu

The hook before Claude's push runs before the line does. `git push origin "$BRANCH"` names no branch it can read. In `git switch spec/a && git push` the branch checked out when the hook runs is not the one pushed, and `git reset`, `git checkout` or `git branch -f` before a push change what goes up; `commit-and-push-judged.C2` leaves these to this intent. An alias or a script is not read at all. R1 cannot hold for these as written.

Proposed: refuse a push whose refs are written with a variable or a command substitution, and one with no branch named on a line that switches branch first, saying to run the push as a command of its own with the branch named. Accept `git reset`, `git branch -f`, aliases and scripts as the limit of reading a command; the git `pre-push` hook, where installed, is told what is sent.

### C4: A git hook already installed keeps judging the checked-out branch
- owner: Bruk Habtu

The script is a file in the repository's hooks folder. One written before this work runs `asdlc branch check` until `asdlc hook new pre-push` is run again, so R3 and R4 do not hold for it.

Proposed: accept it, and say so in `README.md`.

### C5: Accepted work not yet built reads the same lines
- owner: Bruk Habtu

The specs for `guard-ignores-cd` and `push-behind-shell-syntax-seen` change how `src/asdlc/domain/shell.py` finds a push and in which folder. This work needs each push's words as well.

Proposed: build both first, and have their one reading give each push's words.
