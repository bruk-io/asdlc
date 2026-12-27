---
kind: spec
---
# Spec: A commit made in the same command as a push is never judged

## Requirements

### R1: A commit made in the same command line before a push does not reach the remote unless the guard allows its files

This holds in a repository that uses asdlc, and where which repository is pushed cannot be worked out. A repository uses asdlc when its `main` holds a file under `intent/`, or a commit reached from `HEAD`, a branch or a tag holds or has held an asdlc document or a file under `.asdlc/`.

The commit may be made by `git commit`, or by any other git command on the line that makes a commit, such as a merge, a cherry-pick or a revert.

### R2: When a line is refused for what comes before its push, the reason says how to push so that it can be judged

This holds too when the command before the push would have made no commit.

### R3: This work changes nothing about how a push on its own is judged

Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it.

### R4: This work changes nothing for a push on a line with no `cd`, `pushd`, `popd` or `git -C` and no command that can make a commit before the push

Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it. A command that can make a commit is `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull`, `commit-tree`, or `git subtree` with `add`, `merge`, `pull` or `split`, whether or not this run of it would make one. Two forms are not such commands: `git pull --ff-only` with no other word after `pull` than `-q` or `--quiet`, and `git merge`, `rebase`, `cherry-pick`, `revert` or `am` with `--abort` or `--quit` and no other word.

## Design

The design follows what C1 and C2 decide.

The guard hook runs before the line does, so it cannot read a commit the line has yet to make. A line that has a command that can make a commit, and then a push of the same repository, is refused without judging any file (R1).

- The commands are `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull` and `commit-tree`, and `git subtree` with `add`, `merge`, `pull` or `split`. They are refused by name, whether or not this run of one would make a commit, so `git commit --dry-run && git push` is refused (C1). The two forms R4 leaves out are not refused: `git pull --ff-only && git push` and `git merge --abort && git push` run as they do now.
- `src/asdlc/domain/shell.py` gains a function that says whether a line has one of them before a push. It reads with `parts`, which gives each command in order with the folder it runs in, and sees past `( )`, `then`, `env` and `time`.
- `src/asdlc/cli.py`: the guard hook asks that function, which may find a push that `push_folder` does not. A folder cannot be worked out in the cases `guard-ignores-cd.R4` names; whichever of the two is built first adds that to the reading.
  - When the push's folder cannot be worked out, which repository is pushed is not known, so no repository is consulted and the line is refused (C3).
  - Otherwise the pushed repository is consulted. The line is refused when that repository uses asdlc as R1 says, and the commit runs in the same repository or in a folder that cannot be worked out.
  - This work changes nothing for any other line (R3, R4). The test of whether a repository uses asdlc is the one the spec for `guard-leaves-other-repositories-alone` gives the guard; whichever is built first writes it, and the other calls it.
- `src/asdlc/presentation/hook.py` words the refusal (new function): commit first, then run `git push` as a command of its own, and as `git -C <absolute path> push` when the folder could not be worked out (R2).
- This work does not change `plugins/asdlc/hooks/hooks.json`. The spec for `guard-ignores-cd` says, from Claude Code's documentation, that `if` is checked against each subcommand, so `git commit -m x && git push` starts the guard. This was not tried here.
- `tests/domain/test_shell.py` covers the reading, and `tests/test_cli.py` one refused line.

`guard-ignores-cd` is approved and not built, and changes the same two source files. Whichever is built second reads the other's work.

No requirement in force is ended by this spec. `guard-ignores-cd.R6` says a push on a line with none of those words gets today's verdict, and `git commit -m x && git push` is such a line. The spec for `push-behind-shell-syntax-seen`, open in pull request 257, ends it, and is to be merged first (C6).

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push on its own is judged as now. | Not met for `git -C "$DIR" push` once `guard-ignores-cd` is built (C5). This work itself changes nothing about a push on its own (R3): its refusal needs a command that can make a commit before the push |

## Open questions from intent

### Q1: Should such a line be refused outright, or only when what it would commit breaks a rule?
- answer: carried

Neither the intent nor the code settles it. Carried to C1, where it is decided: refused outright.

### Q2: Which other commands before a push on the same line, such as a merge, rebase or switch, change what is pushed and need the same treatment?
- answer: carried

The proposed outcome covers every commit made in the line, so R1 covers any command that makes one. The commands the design does not see are in C4. Which commands that change what is pushed without making a commit need the same is carried to C2, where it is decided: none in this work.

## Areas of concern

### C1: Refusing outright stops lines that would have been allowed
- owner: Bruk Habtu

Refusing outright also refuses `git commit -m x && git push` when every file in the commit is allowed, and agents write that line often. Judging only what would be committed avoids it, but the hook runs first: what `git add`, a script or an edit earlier on the line will put in the commit does not exist yet or is not staged, so a judgement made then can allow a file that goes up.

**Decided 2026-12-25 by an agent in the owner's place:** refuse outright, by name, except the two forms R4 leaves out.

Reason: the hook runs before the commit exists, so it cannot be judged, and R2 says what to run instead. The two forms left out are ordinary work and make no commit: a bare `git pull --ff-only` only moves to commits the branch's upstream already holds. A `git pull --ff-only` that names a source, and `git merge --ff-only`, can bring in another local branch's commits, so they stay refused.

Not taken: judging only what would be committed, which can allow a file that goes up; and reading every command's options, which often do not say whether a commit will be made.

### C2: A command that makes no commit can also change what is pushed
- owner: Bruk Habtu

`git switch`, `git checkout`, `git reset` and `git branch -f` before a push on the same line change which commits go up, after the guard has judged. `git switch spec/a && git push` is judged on the branch left behind.

**Decided 2026-12-25 by an agent in the owner's place:** leave these out of this work.

Reason: this work judges no less than today for them, and judging what is pushed, not what is checked out, is the subject of the intent `guard-judges-what-is-pushed`.

Not taken: refusing `switch`, `checkout`, `reset` and `branch -f` before a push, which would refuse ordinary lines and still not say what is pushed.

### C3: A repository that does not use asdlc, or one that is not known
- owner: Bruk Habtu

`unaccepted-work-on-main.R12` says that in a repository with no `intent/` on its `main`, nothing is refused. A repository whose first intent is not on `main` yet has none there either, and the guard can refuse a push from it today.

When the push's folder cannot be worked out, the repository is not known. A line that clones, changes into the clone, commits and pushes before the folder exists can be for a repository without asdlc.

**Decided 2026-12-25 by an agent in the owner's place:** this work refuses a line in a known repository only when that repository uses asdlc, as R1 says. Where the repository is not known, the line is refused, as `guard-ignores-cd.R4` refuses its push.

Reason: a repository that can be told to use asdlc keeps the whole of R1, and one that cannot is left as it is today. Letting an unknown folder through would leave a commit unjudged in an asdlc repository too. `unaccepted-work-on-main.R12` is read as covering a known repository.

Not taken: testing only for `intent/` on `main`, which leaves a repository unprotected before its first intent is merged; and letting through a line whose folder is unknown. A line that itself adds the first document and pushes is not refused, since nothing is committed when the hook runs.

### C4: Some commits on a line are not seen
- owner: Bruk Habtu

A script, a git alias, a shell function or `bash -c` can commit and the reading does not see it. Nor does it see a git command outside the design's list that makes a commit, such as `git filter-branch` or `git replay`. A loop that pushes and then commits sends the commit on its next turn. A push from another worktree of the same repository can name the branch just committed to. So R1 does not hold for these. The hook may also not start for a line written inside parentheses, which was not tried.

**Decided 2026-12-25 by an agent in the owner's place:** accept these as the limit of reading a command.

Reason: none of them is judged today either.

Not taken: refusing every line that runs a script or an alias before a push.

### C5: A push on its own is also changed by a requirement in force
- owner: Bruk Habtu

`guard-ignores-cd.R4` refuses a push whose folder cannot be worked out, so once built, `git -C "$DIR" push` on its own is not judged as it is today. The constraint here says a push on its own is judged as now. Both cannot hold.

**Decided 2026-12-25 by an agent in the owner's place:** leave `guard-ignores-cd.R4` in force; the constraint is not met for such a push.

Reason: R4 is accepted and judges more than today, and this work changes nothing about it (R3).

Not taken: narrowing R4 so that `git -C "$DIR" push` goes through unjudged.

### C6: Two open specs change the same lines
- owner: Bruk Habtu

R3 of the spec for `push-behind-shell-syntax-seen`, open in pull request 257, replaces `guard-ignores-cd.R6`, and one requirement replaces it. R1 of that spec has `env git push`, `(git push)` and its other forms judged, and the spec in pull request 256 stops refusals in a repository that does not use asdlc. R3 and R4 here speak only of what this work changes, so neither is held back by them.

**Decided 2026-12-25 by an agent in the owner's place:** pull request 257 replaces `guard-ignores-cd.R6`, this spec replaces nothing, and 257 is merged before this one.

Reason: 257's R3 is stated as what that work changes, which holds beside this spec, so each passes `asdlc document check` on its own and together. Merged in the other order, this spec would contradict R6 until 257 landed.

Not taken: R4 here replacing `push-behind-shell-syntax-seen.R3`, which fails the check on this pull request until 257 is on `main`.
