---
kind: spec
---
# Spec: An accepted intent can be ended

## Requirements

### R1: `asdlc intent close <slug>` starts the closing of an accepted intent

It makes the branch `close/<slug>` from `main`, writes `intent/<slug>/closed.md` with its author (git's `user.name`, or `--author`), and prints the path.

### R2: `intent close` refuses a slug whose `intent.md` is not on `main`

It writes nothing, makes no branch, exits 1 and says why.

### R3: `intent close` refuses an intent whose `closed.md` is already on `main`

It writes nothing, makes no branch, exits 1 and says why.

### R4: `intent close` reports the slug's open pull requests on stderr

It names each one on an `intent/`, `spec/`, `plan/`, `tasks/`, `task/` or `change/` branch of the slug, or says that they could not be listed.

### R5: Lint reports a `closed.md` with no reason under `## Why`

The template's placeholder does not count as a reason.

### R6: Lint reports a `closed.md` with no `intent.md` beside it

### R7: A `close/<slug>` branch may add `intent/<slug>/closed.md` and change nothing else

The intent must be on `main`.

### R8: A `close/<slug>` branch may not change a `closed.md` that is already on `main`

### R9: An intent with a `closed.md` reads as `closed`

### R10: Each task of a closed intent that is not done reads as `closed`

A done task still reads as done.

### R11: `task start`, with or without `--resume`, refuses a closed task

It says the task's intent is closed.

### R12: Every requirement of a closed intent reads as retired

One already replaced still reads as replaced.

### R13: Closing an intent leaves what its spec replaces and retires as it was

This holds in every intent.

### R14: `branch new` refuses the branches that build a closed intent

With `closed.md` on `main`, it refuses `intent/<slug>`, `spec/<slug>`, `plan/<slug>`, `tasks/<slug>`, `task/<slug>/<task>` and `change/<slug>`. It refuses `close/<slug>` too, because the intent is closed already. It makes `archive/<slug>` as it does today.

### R15: `spec new`, `plan new` and `task new` refuse to make a branch for a closed intent

### R16: The guard denies every file on a branch that builds a closed intent

This covers the `intent/`, `spec/`, `plan/`, `tasks/`, `task/` and `change/` branches of the slug, so `task stop` pushes nothing.

### R17: A closed intent cannot be named as a new intent's parent

`intent new <child> --parent <slug>` exits 1.

### R18: A closed intent's slug cannot be used again

`intent new <slug>` exits 1.

### R19: An archive branch cannot move or delete a closed intent's documents

With `closed.md` on `main`, the guard denies a change on any `archive/` branch to any file under `intent/<slug>/`. The documents of an intent that is not closed are judged as today.

### R20: The time a closing's pull request waits is counted in `gate-waiting`

## Design

A closing is a person's declaration, so it is a document accepted by a merge. State is worked out from it and written nowhere else.

- `closed.md` has `kind: closed`, `author`, a `# Closed:` heading and `## Why`. `author` is who asked for the closing. Who accepted it is the merge of `close/<slug>` in git and its pull request.
- A closing changes the standing of its own intent's requirements only. It does not undo the spec's `replaces` and `retires`, whether or not anything was built. So it never brings an older requirement back into force, never breaks a lineage, does not depend on which tasks are done, and a merge made after it changes no standing by marking a task done.
- Closing sets a requirement's standing and not its `retired_by`, which stays the slug of a spec whose `retires` names it. Lint's replacement checks do not change, so `<id> is both replaced and retired` is not reported when a later spec replaces a closed intent's requirement. For a requirement retired only by closing, `requirement show` prints `state` as `retired` and `retired-by` empty.
- To change a requirement again after a closed spec replaced it, a later spec replaces the closed intent's requirement. One that the closed spec retired is written again as a new requirement.
- `Stage.CLOSED` comes ahead of the other stages, `State.CLOSED` behind `done` only. `build.refusal` reads the state, for a start and for a resume, so the order of the refusals before it stays: remote and main, uncommitted changes, whether the task exists (exit 3), then the task.
- The guard has one function that says whether an intent is closed, from the files on `main`. `waiting`, `rule`, `intent close` and `intent new` ask it, `intent new` for its slug and for `--parent`, before it touches a branch.
- `spec new`, `plan new`, `task new` and `task stop` get no check of their own. On a branch that already exists the `*new` commands still write a file, and the guard denies its push.
- The slug and ids are held because the documents stay: the guard keeps them on an archive branch (R19).

The files that change:

- `src/asdlc/domain/documents.py`: the kind `closed`, the place of `closed.md`, its `author` key and its `# Closed:` title.
- `src/asdlc/templates/closed.md` (new).
- `src/asdlc/domain/scaffold.py`: the new kind's heading.
- `src/asdlc/domain/lint.py`: R5 and R6.
- `src/asdlc/domain/requirements.py`: the standing of a closed intent's requirements.
- `src/asdlc/domain/tasks.py`: `Stage.CLOSED`, `State.CLOSED`, and which open pull requests are on a slug's branches.
- `src/asdlc/domain/build.py`: the refusal of a closed task.
- `src/asdlc/domain/guard.py`: the `close/<slug>` branch, the closed intent's branches and its documents on an archive branch.
- `src/asdlc/domain/measures.py`: `close` in `_GATES` (R20).
- `src/asdlc/cli.py`: `intent close`, and the checks in `intent new`.
- `src/asdlc/presentation/text.py`: the wording of R4.
- `README.md`: the command and what the guard allows.

No skill is added or changed. No requirement in force is replaced.

Left out: judging whether a built intent met its outcomes; showing who merged a closing; and reading a small intent built on `change/<slug>` as `built`, which it does not today.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| An intent is ended only by a person's merge | Not met for a merge an agent makes under a person's grant: see C9. For the rest: the closing is a file that stops new work once it is on `main` (R7, R9, R14 to R16), and `unaccepted-work-on-main.R1` refuses an agent's merge without a grant |

## Open questions from intent

### Q1: Is ending an intent that was never built the same act as ending one that was built?
- answer: carried

Proposed: yes. Carried to C1.

### Q2: What happens to requirements that are already built when their intent is ended?
- answer: carried

Proposed: retired (R12). Carried to C2.

### Q3: What happens to a task that is claimed or in review when its intent is ended?
- answer: carried

Proposed: it reads as closed and cannot be pushed; nothing is closed or deleted for it. Carried to C3.

### Q4: What happens to the child intents of an intent that is ended?
- answer: carried

Proposed: they stay open. Carried to C4.

### Q5: What happens to the requirements in other intents that an ended intent's spec replaced or retired?
- answer: carried

Proposed: they stay replaced or retired (R13). Carried to C5.

### Q6: What must not break?
- answer: carried

Carried to C6.

### Q7: How will the requester judge that it worked?
- answer: carried

Carried to C7.

## Areas of concern

### C1: One act may not fit both cases
- owner: Bruk Habtu

Proposed: one act, `close`. The reason says which it was.

### C2: Closing retires requirements the code may still meet
- owner: Bruk Habtu

It removes no code. The closing pull request shows one new file, so the person merging has to know what the intent had built.

### C3: Work in flight is stranded, and a stale check can still be merged
- owner: Bruk Habtu

Commits not yet pushed on a closed intent's branch cannot be pushed from it. To keep the code, rename the branch to one asdlc does not name and leave its documents behind. A pull request whose checks passed before the closing stays green until they run again. A spec merged that way takes its `replaces` and `retires` with it. Proposed: do not refuse the closing; the person merging it closes the pull requests that R4 names.

### C4: Child intents outlive their parent
- owner: Bruk Habtu

Proposed: each is closed on its own.

### C5: A requirement replaced by one never built stays out of force
- owner: Bruk Habtu

The code still meets the older requirement, and nothing in force asks for it. A later spec has to ask again. The alternative, dropping the closed spec's `replaces` and `retires`, puts back requirements that a partly or wholly built intent has already changed in the code, and puts back the oldest one when the middle of a chain is closed.

### C6: What must not break has not been said
- owner: Bruk Habtu

Proposed: an intent with no `closed.md` behaves as it does today, `document check` still passes on the documents now on `main`, and no accepted document is edited.

### C7: How success is judged has not been said
- owner: Bruk Habtu

Proposed: the owner closes one real intent that is not going to be built, and `intent show` reads it as `closed`.

### C8: A session could write the reason itself
- owner: Bruk Habtu

Lint checks that a reason is there, not whose it is. Proposed: accept that, since nothing is closed until a person merges.

### C9: A granted agent can merge a closing
- owner: Bruk Habtu

The intent says an intent is ended only by a person's merge. `unaccepted-work-on-main.R5` lets a session's main agent merge once a person has typed `/asdlc:allow-merge`, and that covers a `close/` pull request as much as any other. Read as written, the two cannot both hold: the grant is a person's act, the merge is the agent's. Proposed: a merge a person granted counts as that person's, as it does for every other document. The other choice is to refuse an agent's merge of a closing even with a grant, which the requirements above do not ask for.

### C10: asdlc does not show who merged a closing
- owner: Bruk Habtu

The intent asks for an ended intent to be read with who ended it and why. `closed.md` holds who asked and why, and who merged it is in git and the pull request, which asdlc does not print. Proposed: that is enough, as it is for who accepted any other document.

### C11: A closed intent's documents can no longer be archived
- owner: Bruk Habtu

The intent says an ended intent's slug and requirement ids are not used again, and asdlc holds them only while the documents are there. An `archive/<slug>` branch moves or deletes documents, which would free them, and deleting `closed.md` alone would reopen the intent. Proposed: the guard denies it (R19). The cost is that a closed intent stays under `intent/` and on the lists, and a closing merged by mistake cannot be undone on a branch the guard allows. The other choice is to leave archive branches as they are and accept that archiving a closed intent frees its slug and ids.
