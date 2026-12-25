---
kind: spec
---
# Spec: A commit made in the same command as a push is never judged

## Requirements

### R1: A commit made in the same command line before a push does not reach the remote unless the guard allows its files

Made by `git commit`, or by any other git command on the line that makes a commit, such as a merge, a cherry-pick or a revert.

### R2: When such a line is refused, the reason says how to push so that it can be judged

### R3: A push on its own is judged as now

### R4: A push on a line with no `cd`, `pushd`, `popd` or `git -C`, and no commit made before it, is judged as now

- replaces: guard-ignores-cd.R6

Whether it is judged at all, the checkout it is judged in and the verdict are what they are today.

## Design

The design follows what C1 and C2 propose. Both are still to be decided, and a different decision changes it.

The guard hook runs before the line does, so it cannot read a commit the line has yet to make. A line that has a command that can make a commit, and then a push of the same repository, is refused without judging any file.

- The commands are `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull` and `commit-tree`. They are refused by name, whether or not this run of one would make a commit.
- `src/asdlc/domain/shell.py` gains a function that says whether a line has one of them before a push. It reads with `parts`, which gives each command in order with the folder it runs in, and sees past `( )`, `then`, `env` and `time`.
- `src/asdlc/cli.py`: the guard hook asks that function, which may find a push that `push_folder` does not. It refuses when the two commands run in the same repository, or when either folder cannot be worked out, and only when the pushed repository has a file under `intent/` on its `main` (C3). Every other line is judged as it is now (R3, R4).
- `src/asdlc/presentation/hook.py` words the refusal (new function): commit first, then run `git push` as a command of its own (R2).
- `plugins/asdlc/hooks/hooks.json` stays. The spec for `guard-ignores-cd` says, from Claude Code's documentation, that `if` is checked against each subcommand, so `git commit -m x && git push` starts the guard. This was not tried here.
- `tests/domain/test_shell.py` covers the reading, and `tests/test_cli.py` one refused line.

`guard-ignores-cd` is approved and not built, and changes the same two source files. Whichever is built second reads the other's work.

The requirement that ends is `guard-ignores-cd.R6`: it says a push on a line with none of those words gets today's verdict, and `git commit -m x && git push` is such a line. R4 keeps the rest of it.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push on its own is judged as now. | R3. The new refusal needs a command that makes a commit before the push, so a line that is only a push never gets it |

## Open questions from intent

### Q1: Should such a line be refused outright, or only when what it would commit breaks a rule?
- answer: carried

Neither the intent nor the code settles it. Carried to C1.

### Q2: Which other commands before a push on the same line, such as a merge, rebase or switch, change what is pushed and need the same treatment?
- answer: carried

The proposed outcome covers every commit made in the line, so R1 covers any command that makes one. Which commands that change what is pushed without making a commit need the same is carried to C2.

## Areas of concern

### C1: Refusing outright stops lines that would have been allowed
- owner: Bruk Habtu

Refusing outright also refuses `git commit -m x && git push` when every file in the commit is allowed, and agents write that line often. Judging only what would be committed avoids it, but the hook runs first: what `git add`, a script or an edit earlier on the line will put in the commit does not exist yet or is not staged, so a judgement made then can allow a file that goes up. Proposed: refuse outright, since R2 says what to run instead and the cost is one more command.

### C2: A command that makes no commit can also change what is pushed
- owner: Bruk Habtu

`git switch`, `git checkout`, `git reset` and `git branch -f` before a push on the same line change which commits go up, after the guard has judged. `git switch spec/a && git push` is judged on the branch left behind. Proposed: leave these out of this work. Judging what is pushed, not what is checked out, is the subject of the intent `guard-judges-what-is-pushed`.

### C3: A repository that does not use asdlc
- owner: Bruk Habtu

`unaccepted-work-on-main.R12` says that in a repository with no `intent/` on its `main`, nothing is refused. The guard as it is can still refuse a push there, from a branch named like `spec/a` that holds code. R1 says a commit does not reach the remote unless the guard allows its files, so both cannot hold for a commit and push on such a branch. Proposed: refuse no line in a repository with no `intent/` on its `main`, and accept that R1 does not hold there.

### C4: Some commits on a line are not seen
- owner: Bruk Habtu

A script, a git alias, a shell function or `bash -c` can commit and the reading does not see it. A loop that pushes and then commits sends the commit on its next turn. A push from another worktree of the same repository can name the branch just committed to. So R1 does not hold for these. The hook may also not start for a line written inside parentheses, which was not tried. Proposed: accept these as the limit of reading a command. The git `pre-push` hook from `asdlc hook new pre-push` runs after the commit, so where it is installed it judges the checked-out branch with the commit in it.

### C5: A push on its own is also changed by a requirement in force
- owner: Bruk Habtu

`guard-ignores-cd.R4` refuses a push whose folder cannot be worked out, so once built, `git -C "$DIR" push` on its own is not judged as it is today. The constraint here says a push on its own is judged as now. Proposed: read the constraint as saying this work changes nothing about such a push, and leave `guard-ignores-cd.R4` in force.
