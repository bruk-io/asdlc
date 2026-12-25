---
kind: spec
---
# Spec: The push guard leaves a repository that does not use asdlc alone

## Requirements

### R1: In a repository that does not use asdlc, the hook before `git push` refuses no push

Whatever the branch is named, `spec/<slug>` and `task/<slug>/<task>` included. A repository whose `main` holds nothing under `intent/`, and that has never held an asdlc document, is one. So is a repository with no `main`. Whether a repository that is about to add its first intent is one is not settled here (C1).

### R2: In a repository that does not use asdlc, the git `pre-push` hook that `asdlc hook new` writes refuses no push

A push from a detached HEAD and a push in a repository with no `main` included.

### R3: In a repository with a document under `intent/` on its `main`, a push is judged as now

By the hook before `git push` and by the git `pre-push` hook: the same pushes are refused, for the same files and with the same reasons.

## Design

Today `rule` in `src/asdlc/domain/guard.py` denies every file on a `spec/`, `plan/`, `tasks/`, `task/` or `change/` branch whose document is not on `main`, and every file but `intent.md` on an `intent/` branch. It does not ask whether the repository holds any document. Called with nothing on `main`, on `main` at df090c9, `guard` denied an unrelated file on a branch of each of those kinds.

- `src/asdlc/domain/guard.py` gains one function that says from the files on `main` whether a repository uses asdlc, and `guard` returns no ruling when it does not (R1). `rule` is unchanged.
- The function counts any file under `intent/` on `main`. That is the test the merge gate (`_where` in `src/asdlc/cli.py`) and `plugins/asdlc/scripts/run-gate` apply now, under `unaccepted-work-on-main.R12`. It is a proposal: what it should count is C1 and C3.
- `_guard_hook` in `src/asdlc/cli.py` needs no change: it already lets through a repository with no `main`, and it judges through `guard`.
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
| A repository that uses asdlc is guarded as now. | R3 meets it once a document is on `main`. Not met for a repository whose first intent is not on `main` yet (C1) |

## Open questions from intent

### Q1: What shows that a repository uses asdlc before its first intent is on main?
- answer: carried

Neither the intent nor the code answers it. No command marks a repository as using asdlc when it is taken up. It is carried to C1.

## Areas of concern

### C1: Before its first intent is on main, an asdlc repository is not told apart from any other
- owner: Bruk Habtu

The intent asks that a repository that uses asdlc is guarded as now, and that one that does not is never refused. Today a `spec/<slug>` branch pushed before the first intent is merged is refused, and so is an `intent/<slug>` branch that changes another file. Under the proposed test, both are let through until a document is on `main`, on a person's machine and in CI, since both use `guard`. Nothing on `main` separates such a repository from one that never heard of asdlc.

The ways seen: accept the gap until the first intent is merged; count documents under `intent/<slug>/` on the branch being pushed, so that a branch that carries one is judged; or count a file that a repository commits to say it uses asdlc, such as `.asdlc/policies.md`, which nothing requires today. Proposed: accept the gap, since the first pull request is read by a person and the guard then matches the merge gate. The answer decides what the function in the design counts, so it is wanted before the plan.

### C2: A push whose folder cannot be worked out is to be refused, whatever repository it is from
- owner: Bruk Habtu

`guard-ignores-cd.R4` is accepted and refuses a push whose folder cannot be worked out. Which repository is pushing is then not known, so `cd "$DIR" && git push` into a repository without asdlc is refused. The intent's outcome is that such a push is never refused by asdlc. Both cannot hold. `guard-ignores-cd.C1` proposed to read "a repository" as one that is known. Proposed: the same here, keeping R4 of that spec, and R1 and R2 of this one judged on a repository that can be worked out.

### C3: A folder named intent/ that is not asdlc's counts as using asdlc
- owner: Bruk Habtu

The proposed test counts any file under `intent/`. A repository with source code or notes in a folder of that name at its root is then guarded, and R1 does not hold for it. Counting only `intent/<slug>/intent.md` would let such a repository through, but the guard and the merge gate would then differ, and a repository that had archived every intent would stop being guarded under either test. Proposed: keep the merge gate's test, so that there is one meaning of "uses asdlc", and change both in work of its own if this is met.
