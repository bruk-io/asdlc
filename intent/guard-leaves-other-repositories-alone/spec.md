---
kind: spec
---
# Spec: The push guard leaves a repository that does not use asdlc alone

## Requirements

### R1: In a repository that does not use asdlc, the hook before `git push` refuses no push

Whatever the branch is named, `spec/<slug>` and `task/<slug>/<task>` included. A repository does not use asdlc when its `main` holds nothing under `intent/`, and no commit reached from `HEAD`, a branch or a tag holds or has held an asdlc document or a file under `.asdlc/`. A repository with no `main` is let through as now. An asdlc document is `intent/<slug>/intent.md`, `spec.md`, `plan.md` or `closed.md`, or `intent/<slug>/tasks/<task>/task.md`. This is about the repository a push is from, where that can be worked out (C2).

### R2: In a repository that does not use asdlc, the git `pre-push` hook that `asdlc hook new` writes refuses no push

A push from a detached HEAD and a push in a repository with no `main` included.

### R3: This work changes nothing about how a push is judged in a repository that uses asdlc

One that R1 does not describe and that has a `main`, so also one whose first intent is not on `main` yet. By the hook before `git push` and by the git `pre-push` hook, the verdict, its files and its reasons are the same with this work as without it.

## Design

Today `rule` in `src/asdlc/domain/guard.py` denies every file on a `spec/`, `plan/`, `tasks/`, `task/` or `change/` branch whose document is not on `main`, and every file but `intent.md` on an `intent/` branch. It does not ask whether the repository holds any document. Called with nothing on `main`, on `main` at df090c9, `guard` denied an unrelated file on a branch of each of those kinds.

- `src/asdlc/domain/guard.py` gains one function that says, from the files on `main` and the asdlc paths the repository's commits have held, whether it uses asdlc (R1, R3). `rule` is unchanged.
- It says yes for any file under `intent/` on `main`, the test the merge gate (`_where` in `src/asdlc/cli.py`) and `plugins/asdlc/scripts/run-gate` apply under `unaccepted-work-on-main.R12`, and also for an asdlc document or a file under `.asdlc/` in any commit (C1, C3).
- `src/asdlc/io/git.py` gains a read of those paths, over `HEAD` and every ref, with full history (`git log --all --full-history`), needed only when `main` holds nothing under `intent/`.
- `_guard_hook` and `branch_check` in `src/asdlc/cli.py` read it, and ask the function before they judge. A repository with no `main` is let through by the hook as now.
- The git `pre-push` hook runs `asdlc branch check`, so it takes the same answer. Two cases stop before `guard` is asked (R2):
  - On a detached HEAD, `branch_check` in `src/asdlc/cli.py` stops with a usage error. In a repository with a `main` that does not use asdlc, it prints nothing and exits 0 instead.
  - With no `main`, `asdlc branch check` exits 4. The script that `git_hook` in `src/asdlc/presentation/hook.py` writes lets the push through on that status. The command keeps its status. A hook file written before this change stays as it is until `asdlc hook new pre-push` is run again.
- `asdlc branch check`, run by a person or by CI, prints nothing in a repository that does not use asdlc.
- `tests/domain/test_guard.py` covers the decision, `tests/test_cli.py` one push through each hook in a repository without asdlc, and `tests/presentation/test_text.py` the script.
- `README.md` says that the guard leaves such a repository alone.

No requirement in force is ended. `unaccepted-work-on-main.R12` stays as it is, and `guard-ignores-cd.R4` is C2.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A repository that uses asdlc is guarded as now. | R3 meets it, before and after the first intent is on `main`. Not met where nothing shows the repository uses asdlc (C1) |

## Open questions from intent

### Q1: What shows that a repository uses asdlc before its first intent is on main?
- answer: carried

Neither the intent nor the code answers it. No command marks a repository as using asdlc when it is taken up. It is carried to C1, where it is decided.

## Areas of concern

### C1: Before its first intent is on main, an asdlc repository is not told apart from any other
- owner: Bruk Habtu

The intent asks that a repository that uses asdlc is guarded as now, and that one that does not is never refused. Today a `spec/<slug>` branch pushed before the first intent is merged is refused, and so is an `intent/<slug>` branch that changes another file. A test of `main` alone would let both through.

**Decided 2026-12-25 by an agent in the owner's place:** a repository uses asdlc when `main` holds a file under `intent/`, or any commit on `HEAD`, a branch or a tag holds or has held an asdlc document or a file under `.asdlc/`.

Reason: the guard judges no less in any repository that can be told to use asdlc, its first intent merged or not. What is left is a repository in which no asdlc document or `.asdlc/` file was ever committed: a `spec/`, `plan/`, `tasks/`, `task/`, `change/` or `intent/` branch there is refused today and is let through after this. Nothing separates it from a repository that never heard of asdlc. A shallow clone also hides history that would have shown it, when `main` and the branch now hold nothing.

Not taken: accepting the gap until the first intent is merged, which judges less than today in a repository that uses asdlc; and requiring a new file that says so, which nothing writes today.

### C2: A push whose folder cannot be worked out is to be refused, whatever repository it is from
- owner: Bruk Habtu

`guard-ignores-cd.R4` is accepted and refuses a push whose folder cannot be worked out. Which repository is pushing is then not known, so `cd "$DIR" && git push` into a repository without asdlc is refused. The intent's outcome is that such a push is never refused by asdlc. Both cannot hold. `guard-ignores-cd.C1` proposed to read "a repository" as one that is known.

**Decided 2026-12-25 by an agent in the owner's place:** keep `guard-ignores-cd.R4`; R1 and R2 are about a repository that can be worked out.

Reason: R4 is accepted, and letting an unknown folder through would push an asdlc clone unjudged.

Not taken: replacing R4 so that such a push goes through where the session's folder does not use asdlc. A refusal by `plugins/asdlc/scripts/run-gate` after a failed install is not the guard's judgement and is not changed here.

### C3: A folder named intent/ that is not asdlc's counts as using asdlc
- owner: Bruk Habtu

The proposed test counts any file under `intent/`. A repository with source code or notes in a folder of that name at its root is then guarded, and R1 does not hold for it. Counting only `intent/<slug>/intent.md` would let such a repository through, but the guard and the merge gate would then differ, and a repository that had archived every intent would stop being guarded under either test.

**Decided 2026-12-25 by an agent in the owner's place:** keep the merge gate's test for `main`: any file under `intent/`.

Reason: such a repository is judged today, so nothing changes for it, and the guard and the merge gate keep agreeing.

Not taken: counting only `intent/<slug>/intent.md`, which would guard less than today. Narrowing both is work of its own if this is met.
