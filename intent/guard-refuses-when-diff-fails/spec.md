---
kind: spec
---
# Spec: The guard passes everything when git cannot compute the diff

## Requirements

In these, "the diff fails" means git exits non-zero when asked what a branch changed since it left `origin/main`, or `main` where there is no remote. A `--depth 1` clone with no merge base is one such state.

R1 and R2 apply to a repository that uses asdlc, as `guard-leaves-other-repositories-alone.R1` describes it. In one that does not and has a `main`, `asdlc branch check` still prints nothing and exits 0, so the git `pre-push` hook refuses no push there.

### R1: `asdlc branch check` exits 1 when the diff fails

It prints nothing on stdout, with or without `--json` and `-q`. The git `pre-push` hook that `asdlc hook new` writes exits with the same status, so it stops the push too.

### R2: `asdlc branch check` says why when the diff fails

It says on stderr that what the branch changed could not be worked out, names the branch and the ref it was compared with, and gives what git printed.

### R3: The hook before `git push` refuses the push when the diff fails

This is in a repository that uses asdlc. In one that does not, no push is refused, as now.

### R4: That refusal says why

The reason names the branch and the ref, and gives what git printed.

### R5: `asdlc task stop` refuses when the diff fails

It exits 1, pushes nothing and does not mark the pull request ready. This holds for each of the two times it reads what the branch changed: before and after it merges the remote's `main`.

### R6: That refusal says the diff failed

It gives what git printed, and does not say that the branch changes no file.

### R7: A branch that changes nothing is still taken as changing nothing

Where git can compute the diff and it is empty, `asdlc branch check` exits 0, the hook allows the push, and `asdlc task stop` says the branch changes no file.

### R8: Where git can compute the diff, a branch is judged as now

The verdicts, what is printed and the exit status are the ones given today.

## Design

- `changed_since` in `src/asdlc/io/git.py` gives the files and, when `git diff` fails, what git printed on stderr, as `uncommitted` in the same file does. An empty list with nothing said is a branch that changes nothing.
- The wording of the reason is a function on plain data in `src/asdlc/domain/guard.py`, so that all three callers say the same thing.
- In `src/asdlc/cli.py`, each of the four calls looks at the failure before it looks at the files:
  - `branch_check` fails with status 1 before it prints any ruling. It does not use status 4, which the `pre-push` hook allows through when there is no main. It still takes the diff only after it has found that the repository uses asdlc, so in one that does not it prints nothing and exits 0, as now.
  - `_guard_hook` answers with a denial. It does so after it has found that the repository uses asdlc.
  - `_guarded`, which `task stop` calls before it merges `main`, fails before it says the branch changes no file.
  - `task_stop` fails on the second read, the one after `main` is merged, before it runs a check or pushes.
- `src/asdlc/presentation/hook.py` gets a denial that carries a reason and no list of files.
- Nothing fetches more history to make the diff work. The command says why it stopped and leaves the clone as it is.
- Tests: the wording in `tests/domain/test_guard.py`; the failed and the empty diff on real git in `tests/io/test_git.py`, whose assertions on `changed_since` change shape; the three commands on a clone with no merge base in `tests/test_cli.py` and `tests/test_task_start.py`.
- The intent `guard-judges-what-is-pushed`, and the plans open for `guard-ignores-cd` and `push-behind-shell-syntax-seen` (pull requests #272 and #270), work on the same hook. Whichever is built later keeps the refusal of a failed diff for each branch it judges.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| Where git can compute the diff, the guard judges a branch as it does now. | R8. Only the path where `git diff` exits non-zero changes. |
| A branch that changes nothing is still told apart from a diff that failed. | R6, R7 and the first design point. |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: A branch with no history in common with main can no longer be pushed through the hooks
- owner: asdlc-loop

A branch started with `git switch --orphan`, such as one that publishes a site, has no merge base with `main`, so the diff fails for it however much history the clone holds. Today the guard passes it. Under R1 and R3 it is refused, which is what the intent asks as written.

**Decided 2026-12-25 by an agent in the owner's place:** accept that. Such a branch is refused.

Reason: it is a push the guard cannot judge, and a person can still make it outside the session with `git push --no-verify`.

Not taken: letting such a branch through by name or by its lack of history, which would pass work nobody judged.
