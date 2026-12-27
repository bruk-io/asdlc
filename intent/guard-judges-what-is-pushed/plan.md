---
kind: plan
---
# Plan: The push guard judges the checked-out branch, not the refs being pushed

This plan builds on three pieces of work that are accepted and not all built, in the order the spec's C5 decides: `push-behind-shell-syntax-seen`, then `guard-ignores-cd`, then `commit-and-push-judged`, then this. The steps below call the one reading of a line's pushes that they leave in `src/asdlc/domain/shell.py` "the push reading". None of its code is on `main` as this is written, and the revision of the `guard-ignores-cd` plan is still open (pull request 272), so check the names against `main` before starting a step.

## Files that change

- src/asdlc/domain/shell.py
- src/asdlc/domain/guard.py
- src/asdlc/domain/merge.py
- src/asdlc/io/git.py
- src/asdlc/io/hook.py
- src/asdlc/cli.py
- src/asdlc/presentation/hook.py
- src/asdlc/presentation/text.py
- README.md
- tests/domain/test_shell.py
- tests/domain/test_guard.py
- tests/io/test_git.py
- tests/io/test_hook.py
- tests/presentation/test_hook.py
- tests/presentation/test_text.py
- tests/test_cli.py

## Order of work

### Step 1: Say when what a branch changed cannot be read

Groundwork for steps 3 and 4, which refuse on it. `changed_since` in `src/asdlc/io/git.py` returns an empty tuple when `git diff` fails. Have it return the files and, when git fails, what git printed on stderr, or None when it answered, as `uncommitted` in the same file does. This is the shape the spec of `guard-refuses-when-diff-fails` gives it: if that work is already on `main`, this step is done, and its refusal is the one steps 3 and 4 give for each branch.

Otherwise each caller in `src/asdlc/cli.py` (`branch_check`, `_guarded`, `task_stop` and `_guard_hook`) takes the files and drops the message, so it does what it does now. `tests/io/test_git.py` changes its assertions on `changed_since` to the new shape, and adds a diff with no merge base and one of a name git cannot resolve.

### Step 2: Decide which refs a push sends are judged, and under which name

Groundwork for steps 3 and 4. In `src/asdlc/domain/guard.py`, add a record of one ref a push sends (the source as written, the local branch it names or "", and the full destination ref, as step 4 qualifies a short one, or "" for a deletion) and a function that turns a tuple of them into what to judge: for each, the name to judge under and what to take the diff of.

- A deletion, and a destination outside `refs/heads`, give nothing (the spec's C2).
- A destination of `refs/heads/<name>` is judged as `<name>`.
- A destination of `refs/heads/main` is judged as the local branch sent, with `HEAD` and `@` standing for the checked-out one, and as `main` when what is sent names no local branch.

Each result goes to `guard`, which does not change. `tests/domain/test_guard.py` covers each case on plain records.

### Step 3: Have the git pre-push hook judge what git names
- delivers: R3, R4

- In `src/asdlc/io/hook.py`, read the lines git writes to a `pre-push` hook: local ref, local commit, remote ref, remote commit. A local commit of all zeros is a deletion. The local ref is a local branch when it starts with `refs/heads/`, or is `HEAD` or `@` on a branch.
- In `src/asdlc/cli.py`, add a `pre-push` entry to `_HOOKS`, and name it in the docstring of `hook run`. It lets the push through, printing nothing, where there is no repository or no `main`, or the repository does not use asdlc (`_uses_asdlc`). Otherwise it makes a record of step 2 from each line, takes the diff of the local commit with `changed_since` against `git.base`, and runs `guard` for each. It reports every branch denied and every one whose diff failed, then exits 1.
- In `src/asdlc/presentation/text.py`, word both refusals for stderr. A denial names the branch and each file with its reason. A diff that failed names what was sent, says that its changes since `main` could not be read, and says to make the branch or fetch the history first and then push as a command of its own.
- In `src/asdlc/presentation/hook.py`, the script of `git_hook` keeps its mark and its message for a missing `asdlc`, and ends with `exec asdlc hook run pre-push` in place of `asdlc branch check` and the handling of status 4.
- `README.md` says that the git hook judges what is pushed, and that one already installed has to be written again with `asdlc hook new pre-push`, after the installed `asdlc` is upgraded (the spec's C4).

Tests: `tests/io/test_hook.py` for the lines, a deletion among them; `tests/presentation/test_text.py` for the words and the script. In that file the two tests of the script, and in `tests/test_cli.py` `test_hook_new_leaves_a_hook_it_did_not_write_unless_forced`, which looks for `asdlc branch check` in the script, change with it. `test_the_git_hook_script_passes_on_every_status_but_4_with_no_main` in `tests/test_cli.py` tests logic that leaves the script: replace it with a test that the script exits with the status of `asdlc`, and one that a repository that uses asdlc and has no `main` can push. Add to `tests/test_cli.py`, with a real push through the installed hook: from another branch, denied for the branch sent; from a detached HEAD; a deletion and a tag from a branch the guard denies, both allowed.

### Step 4: Judge every ref the hook before Claude's push can read
- delivers: R1, R2, R5, R8, R9

This is the riskiest step.

- In `src/asdlc/domain/shell.py`, have the push reading give each push's words after `push`, beside its folder. Move the split of those words into options and the rest, now in `_push_moves` in `src/asdlc/domain/merge.py` with `_PUSH_VALUES`, to `shell.py`, and have both use it. Read from the rest the remote (or `--repo`) and the refspecs, `+` and `tag <name>` among them, and `--delete`, `-d`, `--tags`, `--all`, `--branches` and `--mirror`. `--dry-run` and `-n` change nothing here, though the merge gate takes them to do nothing.
- A push that only today's reading (`push_folder`) finds has no words. Judge the checked-out branch for it, as now. A line in which no reading finds a push stays unjudged.
- In `src/asdlc/io/git.py`, add reads for what the words do not say: whether a name is a local branch or a tag, the local branches, the branches of a remote as its remote-tracking refs, and the values of `remote.<name>.push` (all of them). `setting` already reads `push.default`, `remote.pushDefault`, `branch.<name>.pushRemote`, `branch.<name>.remote` and `branch.<name>.merge`.
- In `src/asdlc/domain/guard.py`, add the function that turns a push's words and those facts into the records of step 2:
  - `--delete`, a refspec `:<name>` and `--tags` with no refspec send no branch. `--tags` beside refspecs adds none.
  - `--all`, `--branches` and `--mirror` send every local branch.
  - A refspec with no `:` whose source is `HEAD` or `@` (`git push origin HEAD`, `git push -u origin HEAD`), written on the line or as a value of `remote.<name>.push`, is read as the checked-out branch going to the same name on the remote. `remote.<name>.push` and `push.default=upstream` map a branch written by its name, not `HEAD`. On a detached HEAD git refuses such a push, so it sends no branch. It is never judged as a branch called `HEAD` or `@`.
  - A destination written after `:` is made a full ref by the first of these that fits, as git does:
    1. One under `refs/` is as written.
    2. One that names a ref the remote is seen to have is that ref: `x` or `heads/x` is `refs/heads/x` when the remote has the branch `x`, whatever the source.
    3. A source that is a tag puts it under `refs/tags/`, so in `git push origin v1:v1` the destination is `refs/tags/v1`.
    4. Anything else goes under `refs/heads/`. From a branch, git sends `heads/x` or `tags/x` that the remote does not have to `refs/heads/heads/x` or `refs/heads/tags/x`, so it is judged as the branch `heads/x` or `tags/x`.
  - A refspec with no `:` that names a tag sends no branch. One that names a branch goes where `remote.<name>.push` maps it, else to the upstream's name when `push.default` is `upstream`, else to the same name. One that names neither is kept, so that its diff fails or git's own reading of it is judged.
  - A refspec `:` sends each local branch the remote also has, and a `*` pattern each branch it matches.
  - With no refspec, `remote.<name>.push` decides when it is set. Otherwise `push.default` does: `simple` (the default) and `current` send the checked-out branch to the same name, `upstream` to the upstream's name, `matching` as `:`, and `nothing` sends none. On a detached HEAD only `matching` and `remote.<name>.push` send anything.
- In `src/asdlc/cli.py`, `_guard_hook` reads those facts for each push of the line once the repository is known to use asdlc, takes the diff of each source, and judges each. It writes one JSON object at most, so it gathers every denied branch and every failed diff of the line first.
- In `src/asdlc/presentation/hook.py`, `push_denial` names each denied branch with its files (R1), and a failed diff says what step 3's message says (R8).
- `README.md` says that the guard judges the branches a push sends, not the one checked out.

Tests: `tests/domain/test_shell.py` for the words; `tests/domain/test_guard.py` for each case above, each way of qualifying a destination among them; `tests/io/test_git.py` for the new reads; `tests/presentation/test_hook.py` for the words of the denial; `tests/test_cli.py` with `guard_hook` for a push from another branch, from a detached HEAD, of a deletion, of a tag (`v1` and `v1:v1`), of `HEAD` and `@` with no `:` (with `-u`, with `push.default` as `upstream`, and on a detached HEAD), to another name, a dry run, two denied branches in one push, and a source git cannot resolve.

### Step 5: Refuse a push whose words do not say what it sends
- delivers: R6, R7

- In `src/asdlc/domain/shell.py`, have the push reading also give, for each push, the first word after `push` that holds a variable or a command substitution the shell would expand (so not one in single quotes or backslashed), and each `git switch` or `git checkout` before it on the line, with its folder and whether that folder is unknown (the field `guard-ignores-cd` adds).
- In `src/asdlc/domain/guard.py`, add the function that refuses a push that has such a word, and a push with no refspec and none of `--all`, `--branches`, `--mirror` and `--tags`, or with `HEAD` or `@` as a source, when one of those switches is in the same repository or in a folder that is unknown. It takes plain data, the repository of the push and of each switch among it, and reads nothing: `domain` imports nothing from `io`.
- In `src/asdlc/cli.py`, `_guard_hook` resolves the folder of each push and of each switch before it with `git.repository` and passes the results to that function. A folder that the reading marks unknown, or for which `git.repository` gives None, is passed as unknown. A refused push is not judged: no facts or diff are read for it. Its refusal goes into the one JSON object of step 4, beside the denied branches and failed diffs of the line's other pushes.
- In `src/asdlc/presentation/hook.py`, add the words of R7 to that denial: the line does not say what the push sends; it names the variable, the substitution or the switching command; and it asks for the push as a command of its own with each branch written out.
- `README.md` says which pushes are refused for this, in place of saying that a push with a `$` or a backtick is also judged as the checked-out branch.

Tests: `tests/domain/test_shell.py` for `"$BRANCH"`, `$(git branch --show-current)`, backquotes, a single-quoted `$`, and a switch before and after a push; `tests/domain/test_guard.py` for the refusals, with `git switch x && git push origin spec/a` allowed to be judged; `tests/presentation/test_hook.py` for the words; `tests/test_cli.py` with `guard_hook` for one line of each kind, a switch in another repository that is allowed to be judged, and a line with a refused push and a denied one that gives one JSON object naming both.

## Risks

- Step 4 works out from configuration what git will send. A rule of git that it gets wrong can leave a branch unjudged in the hook before Claude's push. The remote-tracking refs stand for what the remote has, so `:` and `matching` are judged on what was last fetched. Where the git `pre-push` hook is installed, git names the refs itself.
- The hook does not see the remote's tags. A push from a branch to a name that is only a tag on the remote, such as `work:v1`, is judged as a branch of that name, though git sends it to the tag.
- `--all` and `--mirror` judge every local branch, so an old local branch with files it may not change, or with no history in common with `main`, refuses the whole push (R1, R8).
- A script written by step 3 calls `asdlc hook run pre-push`. An older `asdlc` on a person's `PATH` has no such hook and exits 3, so every push stops until it is upgraded.
- A hook file written before this work goes on judging the checked-out branch (the spec's C4).
- The limits of reading a command stay: `git reset`, `git branch -f`, a change of configuration or an alias or script before the push (the spec's C3). `git push origin "$(git branch --show-current)"` and `git switch -c spec/a && git push -u origin spec/a` are refused.
- `git push origin work:spec/a` is judged as `spec/a`, not `work`, and a destination of `main` as the branch sent (the spec's C1). A tag, or any ref outside `refs/heads`, is not judged (C2).
- Steps 4 and 5 change the push reading that `push-behind-shell-syntax-seen`, `guard-ignores-cd` and `commit-and-push-judged` build or change (the spec's C5), and step 4 moves code the merge gate reads. `tests/domain/test_merge.py` passes unchanged.

## Proof

- R1: `tests/test_cli.py`, `guard_hook` from another branch and from a detached HEAD is denied and names the branch and files, two denied branches are both named, and a dry run is denied as the push is.
- R2: `tests/domain/test_guard.py`, `--delete`, `:old`, a tag and `refs/notes/commits` send no branch; `tests/test_cli.py`, a deletion and a tag from a denied branch are allowed by `guard_hook`.
- R3: `tests/test_cli.py`, a real push through the installed hook of a branch other than the one checked out, and from a detached HEAD, is stopped and names it.
- R4: `tests/test_cli.py`, a real deletion and a real tag push through the installed hook go through from a denied branch and from a detached HEAD.
- R5: the tests of the guard hook and of the git hook on `main` for a push of the checked-out branch pass with the same verdicts; `tests/domain/test_guard.py`, a bare push, a push of the current branch by name and a push of `HEAD` or `@` with no `:` give that branch and name; `tests/test_cli.py`, `git push origin HEAD` and `git push -u origin HEAD` on a `spec/` branch that changes code are denied by `guard_hook`.
- R6: `tests/domain/test_shell.py` and `tests/domain/test_guard.py`, the cases of step 5; `tests/test_cli.py`, one denied line of each kind.
- R7: `tests/presentation/test_hook.py`, the reason holds the cause and asks for the push on its own with each branch written out.
- R8: `tests/io/test_git.py`, a diff with no merge base gives git's message and an unchanged branch does not; `tests/test_cli.py`, both hooks refuse a source git cannot resolve or with no merge base.
- R9: `tests/domain/test_guard.py`, `work:spec/a`, `spec/a:main`, `HEAD:main` on a branch and on a detached HEAD, and a commit sent to `main`.
- All of them: `just check` exits 0.
