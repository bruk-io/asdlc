---
kind: spec
---
# Spec: A commit made in the same command as a push is never judged

## Requirements

### R1: A commit made in the same command line before a push does not reach the remote unless the guard allows its files

Made by `git commit`, or by any other git command on the line that makes a commit, such as a merge, a cherry-pick or a revert.

### R2: When a line is refused for what comes before its push, the reason says how to push so that it can be judged

This holds too when the command before the push would have made no commit.

### R3: This work changes nothing about how a push on its own is judged

Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it.

### R4: This work changes nothing for a push on a line with no `cd`, `pushd`, `popd` or `git -C` and no command that can make a commit before the push

- replaces: guard-ignores-cd.R6

Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it. A command that can make a commit is `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull`, `commit-tree`, or `git subtree` with `add`, `merge`, `pull` or `split`, whether or not this run of it would make one.

## Design

The design follows what C1 and C2 propose. Both are still to be decided, and a different decision changes it.

The guard hook runs before the line does, so it cannot read a commit the line has yet to make. A line that has a command that can make a commit, and then a push of the same repository, is refused without judging any file (R1).

- The commands are `git commit`, `merge`, `rebase`, `cherry-pick`, `revert`, `am`, `pull` and `commit-tree`, and `git subtree` with `add`, `merge`, `pull` or `split`. They are refused by name, whether or not this run of one would make a commit, so `git pull --ff-only && git push`, `git merge --abort && git push` and `git commit --dry-run && git push` are refused (C1).
- `src/asdlc/domain/shell.py` gains a function that says whether a line has one of them before a push. It reads with `parts`, which gives each command in order with the folder it runs in, and sees past `( )`, `then`, `env` and `time`.
- `src/asdlc/cli.py`: the guard hook asks that function, which may find a push that `push_folder` does not. A folder cannot be worked out in the cases `guard-ignores-cd.R4` names; whichever of the two is built first adds that to the reading.
  - When the push's folder cannot be worked out, which repository is pushed is not known, so no repository is consulted and the line is refused (C3).
  - Otherwise the pushed repository is consulted. The line is refused when that repository has a file under `intent/` on its `main`, and the commit runs in the same repository or in a folder that cannot be worked out.
  - This work changes nothing for any other line (R3, R4).
- `src/asdlc/presentation/hook.py` words the refusal (new function): commit first, then run `git push` as a command of its own, and as `git -C <absolute path> push` when the folder could not be worked out (R2).
- This work does not change `plugins/asdlc/hooks/hooks.json`. The spec for `guard-ignores-cd` says, from Claude Code's documentation, that `if` is checked against each subcommand, so `git commit -m x && git push` starts the guard. This was not tried here.
- `tests/domain/test_shell.py` covers the reading, and `tests/test_cli.py` one refused line.

`guard-ignores-cd` is approved and not built, and changes the same two source files. Whichever is built second reads the other's work.

The requirement that ends is `guard-ignores-cd.R6`: it says a push on a line with none of those words gets today's verdict, and `git commit -m x && git push` is such a line. R4 keeps less than the rest of it: it says only that this work changes nothing for the lines it names, so that other work can change them. The open spec in pull request 257 ends the same requirement (C6).

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push on its own is judged as now. | Not met for `git -C "$DIR" push` once `guard-ignores-cd` is built (C5). This work itself changes nothing about a push on its own (R3): its refusal needs a command that can make a commit before the push |

## Open questions from intent

### Q1: Should such a line be refused outright, or only when what it would commit breaks a rule?
- answer: carried

Neither the intent nor the code settles it. Carried to C1.

### Q2: Which other commands before a push on the same line, such as a merge, rebase or switch, change what is pushed and need the same treatment?
- answer: carried

The proposed outcome covers every commit made in the line, so R1 covers any command that makes one. The commands the design does not see are in C4. Which commands that change what is pushed without making a commit need the same is carried to C2.

## Areas of concern

### C1: Refusing outright stops lines that would have been allowed
- owner: Bruk Habtu

Refusing outright also refuses `git commit -m x && git push` when every file in the commit is allowed, and agents write that line often. Judging only what would be committed avoids it, but the hook runs first: what `git add`, a script or an edit earlier on the line will put in the commit does not exist yet or is not staged, so a judgement made then can allow a file that goes up. Proposed: refuse outright, since R2 says what to run instead and the cost is one more command.

Refusing by name also refuses lines that make no commit at all, such as `git pull --ff-only && git push`, `git merge --abort && git push` and `git commit --dry-run && git push`. Telling these apart means reading each command's options, and for `git pull` or `git merge` the options often do not say whether a commit will be made. Proposed: accept this too, with the same way out.

### C2: A command that makes no commit can also change what is pushed
- owner: Bruk Habtu

`git switch`, `git checkout`, `git reset` and `git branch -f` before a push on the same line change which commits go up, after the guard has judged. `git switch spec/a && git push` is judged on the branch left behind. Proposed: leave these out of this work. Judging what is pushed, not what is checked out, is the subject of the intent `guard-judges-what-is-pushed`.

### C3: A repository that does not use asdlc, or one that is not known
- owner: Bruk Habtu

`unaccepted-work-on-main.R12` says that in a repository with no `intent/` on its `main`, nothing is refused. The guard as it is can still refuse a push there, from a branch named like `spec/a` that holds code. R1 says a commit does not reach the remote unless the guard allows its files, so both cannot hold for a commit and push on such a branch. Proposed: where the pushed repository is known and has no `intent/` on its `main`, this work refuses nothing, and accept that R1 does not hold there.

When the push's folder cannot be worked out, the repository is not known. `cd "$DIR" && git commit -m x && git push`, and a line that clones, changes into the clone, commits and pushes before the folder exists, can be for a repository without asdlc. R12, and R1 of the open spec in pull request 256, say nothing is refused there, and R1 here says an unjudged commit does not reach the remote. Both cannot hold. Proposed: refuse the line, as `guard-ignores-cd.R4` refuses its push, and read neither requirement as met for it. Letting it through instead would mean R1 does not hold for any such line, in an asdlc repository too.

### C4: Some commits on a line are not seen
- owner: Bruk Habtu

A script, a git alias, a shell function or `bash -c` can commit and the reading does not see it. Nor does it see a git command outside the design's list that makes a commit, such as `git filter-branch` or `git replay`. A loop that pushes and then commits sends the commit on its next turn. A push from another worktree of the same repository can name the branch just committed to. So R1 does not hold for these. The hook may also not start for a line written inside parentheses, which was not tried. Proposed: accept these as the limit of reading a command. The git `pre-push` hook from `asdlc hook new pre-push` runs after the commit, so where it is installed it judges the checked-out branch with the commit in it.

### C5: A push on its own is also changed by a requirement in force
- owner: Bruk Habtu

`guard-ignores-cd.R4` refuses a push whose folder cannot be worked out, so once built, `git -C "$DIR" push` on its own is not judged as it is today. The constraint here says a push on its own is judged as now. Both cannot hold. Proposed: leave `guard-ignores-cd.R4` in force and accept that the constraint is not met for such a push. This work changes nothing about it (R3).

### C6: Two open specs change the same lines
- owner: Bruk Habtu

R3 of the spec for `push-behind-shell-syntax-seen`, open in pull request 257, also replaces `guard-ignores-cd.R6`. One requirement replaces it, so with both specs as written `asdlc document check` fails once both are on `main`. Whichever merges second has to change first: if 257 merges first, R4 here replaces `push-behind-shell-syntax-seen.R3` instead; if this one merges first, R3 there replaces `commit-and-push-judged.R4` instead. Proposed: make that change on the second pull request before it is merged.

R1 of that spec has `env git push`, `(git push)` and its other forms judged, and R1 of the spec in pull request 256 stops refusals in a repository that does not use asdlc. R3 and R4 here speak only of what this work changes, so neither is held back by them.
