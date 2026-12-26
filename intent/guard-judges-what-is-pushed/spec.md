---
kind: spec
---
# Spec: The push guard judges the checked-out branch, not the refs being pushed

## Requirements

In these requirements a repository is one that uses asdlc: in any other, nothing is refused (`unaccepted-work-on-main.R12`). What a push sends is what its words name, read with the repository as it stands when the hook runs, for the hook before Claude's push, and what git names to the hook, for the git `pre-push` hook.

### R1: The hook before Claude's push judges every branch the push sends

Whichever branch is checked out, and also on a detached HEAD. The push is refused when the guard denies any branch it sends, and the refusal names the branch and the files. Each branch is judged on the files it changed since it left `main`. A dry run is judged as the push it rehearses. A push that R6 refuses is not judged. C3 names what can change after the hook has read, or is not read.

### R2: The hook before Claude's push does not refuse a push that sends no branch for what the checked-out branch holds

A push sends no branch when it only deletes refs, or sends only to refs outside `refs/heads`, such as a tag or a note: `git push origin --delete old`, `git push origin :old`, `git push origin v1` and `git push origin refs/notes/commits`. R6 still refuses such a line when it is written with a variable or a command substitution.

### R3: The git `pre-push` hook judges every branch the push sends

As R1, for the hook file that `asdlc hook new pre-push` writes. The branches are the refs under `refs/heads` on the remote that git names to the hook as sent. R6 does not apply to it.

### R4: The git `pre-push` hook does not refuse a push that sends no branch for what the checked-out branch holds

As R2 says what sends no branch. This holds on a detached HEAD too.

### R5: This work changes nothing about how a push that sends only the checked-out branch, to the same name, is judged

Whether it is judged at all, the checkout it is judged in and the verdict are the same with this work as without it, in both hooks, a dry run among them. The exceptions are the pushes that R6 and R8 refuse.

### R6: The hook before Claude's push refuses a push whose words do not say what it sends

Two kinds of push are refused:

- one with a variable or a command substitution in any word after `push`;
- one with no ref written and none of `--all`, `--branches`, `--mirror` and `--tags`, or with `HEAD` or `@` as what it sends, when a `git switch` or `git checkout` of the same repository, or of a folder that cannot be worked out, comes before it on the line. Both commands are taken by name, whatever their arguments.

### R7: The refusal of R6 says why and what to run instead

It says that the line does not say what the push sends, names the variable, substitution or switching command that is the cause, and asks for the push as a command of its own with each branch written out.

### R8: A push that sends a branch whose changed files cannot be read is refused

In both hooks. This is so when git cannot resolve what is sent, such as a branch made earlier on the same line or a mistyped name, and when it has no merge base with `main`. An empty list of changed files is not such a case. The refusal names what was sent, says that its changes since `main` could not be read, and says to make the branch or fetch the history first and then push as a command of its own.

### R9: A branch is judged under its name on the remote, and a push to `main` under the name of the branch sent

`git push origin work:spec/a` is judged as `spec/a`, from any branch or from a detached HEAD. When the destination is `main`, the name is that of the local branch sent, with `HEAD` and `@` standing for the checked-out one, so `git push origin spec/a:main` is judged as `spec/a`. When the destination is `main` and what is sent names no local branch, such as a commit or `HEAD` on a detached HEAD, it is judged as `main`.

## Design

What the code does today, read on `main`: `_guard_hook` in `src/asdlc/cli.py` judges `git.current_branch(root)` on the diff of `HEAD`, whatever the push names. The script that `git_hook` in `src/asdlc/presentation/hook.py` writes runs `asdlc branch check` with no branch, and reads nothing of what git gives it.

- Both hooks come to one decision. A function in `src/asdlc/domain/guard.py` takes what a push sends, one record for each ref with what is sent and where it goes, and says which are judged and under which branch name. A deletion, and a destination outside `refs/heads`, are passed over (R2, R4, C2). Each of the rest is named as R9 says and goes to `guard`, which is unchanged. Where a refspec has no `:`, the destination is the one git would use, which `remote.<name>.push` and `push.default` can change.
- `git.changed_since` in `src/asdlc/io/git.py` already takes the branch or commit to compare, so each ref is judged on its own commits, not on `HEAD` (R1, R3). It returns an empty tuple today when git fails. It is to say that it failed, apart from a branch that changed nothing, and both hooks refuse on that (R8). Its other callers, `asdlc branch check` and `asdlc task stop` among them, keep what they do now: that is the intent `guard-refuses-when-diff-fails`.
- `src/asdlc/domain/shell.py` gains a function that reads the refs from the words of a `git push`: refspecs, `--delete`, `--tags`, `--all`, `--branches`, `--mirror` and `--dry-run`. `_push_moves` in `src/asdlc/domain/merge.py` already reads most of these for the merge gate, and the two should share the reading of options and no more: the merge gate takes `--dry-run` and `-n` to do nothing, and the guard judges a dry run like any push (R1, R5).
- The same reading says when a push's words do not say what it sends (R6): a variable or a command substitution after `push`, or a `git switch` or `git checkout` before a push that names no branch. `src/asdlc/presentation/hook.py` words the refusals of R7 and R8.
- What the words do not say comes from git, through new reads in `src/asdlc/io/git.py`: whether a name is a branch or a tag, the local branches for `--all`, `--branches` and `--mirror`, and, for a push with no refspec, `push.default` and `remote.<name>.push`.
- The git hook's script runs `asdlc hook run pre-push` in place of `asdlc branch check`. That hook reads the lines git writes to the script's standard input, each with the local ref, its commit, the remote ref and the remote's commit; a deletion has a commit of all zeros. `src/asdlc/io/hook.py` reads them, `src/asdlc/cli.py` decides through the function above, and `src/asdlc/presentation/text.py` words what is refused. It lets the push through where the repository has no `main` or does not use asdlc, as the script does today.
- `asdlc branch check`, run by a person or by CI, is unchanged.
- `src/asdlc/presentation/hook.py` names each denied branch in the refusal (R1).
- `tests/domain/test_guard.py` and `tests/domain/test_shell.py` cover which refs are judged and under which name (R9), and which lines are refused (R6). `tests/io/test_git.py` covers the new reads and a diff that fails, and `tests/test_cli.py` one push through each hook from another branch, from a detached HEAD, of a deletion and of a tag, and one refused for a ref git cannot resolve.
- `README.md` says that the guard judges what is pushed, and that a git `pre-push` hook already installed has to be written again with `asdlc hook new pre-push` (C4).

No requirement in force is ended.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A push of the checked-out branch is judged as now. | R5 meets it for a push to the same name, except where R6 or R8 refuses. It is not met for those, nor for a push of the checked-out branch to another name, which is judged under that name (R9, C1) |

## Open questions from intent

### Q1: Under which branch name is a push judged when it sends one branch to another name?
- answer: carried

The intent does not say. In the code, CI runs `asdlc branch check "$GITHUB_HEAD_REF"`, so a pull request is judged under the name on the remote, but nothing says a push is to be judged the same way. Carried to C1, where it is decided: the name on the remote, and for `main` the name of the branch sent (R9).

### Q2: Should a tag that carries commits not on main be judged?
- answer: carried

Neither the intent nor the code says. Carried to C2, where it is decided: a tag is not judged.

## Areas of concern

### C1: The name a branch is judged under, when it is sent to another name
- owner: Bruk Habtu

By the name on the remote, `git push origin work:spec/a` from `work` is judged as `spec/a`, which differs from now, although it is a push of the checked-out branch, which the constraint says is judged as now. By the local name, the constraint holds, but the hook and the pull request's check can disagree, and `git push origin HEAD:spec/a` from a detached HEAD has no local name.

A destination of `main` needs its own answer. Judged as `main`, `git push origin spec/a:main` is denied for its document, where `unaccepted-work-on-main.R5` says a session with a grant can push to `main`.

**Decided 2026-12-25 by an agent in the owner's place:** judge by the name on the remote, and read the constraint as a push to the same name. For a destination of `main`, judge under the name of the local branch sent, and as `main` when what is sent names none (R9).

Reason: the name on the remote is the one CI judges the pull request under. Judged as `main`, documents are refused and other files are not, which is also what the guard gives on a detached HEAD today.

Not taken: judging by the local name, which lets the hook and the pull request's check disagree and gives no name on a detached HEAD.

### C2: A tag, or another ref that is not a branch, can carry commits that no branch check has seen
- owner: Bruk Habtu

`git push origin v1` sends every commit the tag holds that the remote lacks, and so can a push to any ref outside `refs/heads`, such as `git push origin HEAD:refs/notes/x`. The proposed outcome only says that a tag is not refused for what the checked-out branch holds.

**Decided 2026-12-25 by an agent in the owner's place:** judge only what goes to a ref under `refs/heads`. Tags and every other ref are passed over.

Reason: they move no branch, no pull request is made of them, and there is no branch name to judge them under.

Not taken: judging their commits under the name of the branch sent or checked out, which would refuse the tag push the intent says is not refused.

### C3: A line does not always say what the push sends
- owner: Bruk Habtu

The hook before Claude's push runs before the line does. `git push origin "$BRANCH"` names no branch it can read, and in `git switch spec/a && git push` the branch checked out when the hook runs is not the one pushed. `commit-and-push-judged.C2` leaves the commands that change what is pushed to this intent.

**Decided 2026-12-25 by an agent in the owner's place:** refuse the two kinds of push in R6, and accept the following as the limit of reading a command:

- `git reset`, `git branch -f`, `git update-ref` and any other command before the push that moves a branch or renames it, where the branch exists when the hook runs. It is judged as it stood then.
- A command before the push that changes `push.default`, `remote.<name>.push` or a branch's upstream.
- A switch made by anything other than a `git switch` or `git checkout` the reading sees.
- A push or a switch in an alias, a script, a shell function or `bash -c`, and any way of writing a push that `push-behind-shell-syntax-seen.C5` leaves unread.

Where the git `pre-push` hook is installed, git tells it what is sent, so these do not hide a branch from it. It runs only when the line has not turned it off, as `--no-verify` does.

Reason: the words and the repository before the line runs cannot say what these will send, and R7 says what to run instead for the lines that are refused. The price is that `git push origin "$(git branch --show-current)"`, `git checkout -- file && git push` and `git switch -c spec/a && git push -u origin spec/a` are refused.

Not taken: refusing `reset` and `branch -f` before a push, which would refuse ordinary lines and still not say what is pushed; and letting a line that cannot be read through, which would leave the branch it sends unjudged.

### C4: A git hook already installed keeps judging the checked-out branch
- owner: Bruk Habtu

The script is a file in the repository's hooks folder. One written before this work runs `asdlc branch check` until `asdlc hook new pre-push` is run again, so R3, R4 and R8 do not hold for it.

**Decided 2026-12-25 by an agent in the owner's place:** accept it, and say so in `README.md`.

Reason: the script is the repository's own file, and `asdlc hook new pre-push` already replaces one that asdlc wrote.

Not taken: rewriting an installed hook when a session starts.

### C5: Accepted work not yet built reads the same lines
- owner: Bruk Habtu

The specs for `push-behind-shell-syntax-seen`, `guard-ignores-cd` and `commit-and-push-judged` change `src/asdlc/domain/shell.py` and the guard hook. This work needs from them every push of a line, its words and its folder.

**Decided 2026-12-25 by an agent in the owner's place:** build in this order: `push-behind-shell-syntax-seen`, then `guard-ignores-cd`, then `commit-and-push-judged`, then this. The one reading that the first brings in gives each push's words to this work.

Reason: `push-behind-shell-syntax-seen.C4` already puts it before `guard-ignores-cd`. The other three are accepted and this is not, and R6 and R8 use the folder of a push and of the command before it, which they bring in.

Not taken: building this first, on a reading that the other three then replace.
