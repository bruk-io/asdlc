---
kind: spec
---
# Spec: The spec and plan skills claim to revise a document but their command fails on an existing one

## Requirements

In these requirements, "the two skills" are `generating-a-spec` and `generating-a-plan`, and "the document" is an intent's `spec.md` or its `plan.md`. A document is "accepted" when it is on the remote's `main`, or on the local `main` when there is no remote. It is a "draft" when it is on its own branch and is not accepted.

### R1: A revision of an accepted spec is a pull request from `spec/<slug>` that changes only that `spec.md`

The branch starts from `main`, so the text revised is the accepted one. A branch left over from an earlier pass is C1.

### R2: A revision of an accepted plan is a pull request from `plan/<slug>` that changes only that `plan.md`

The branch starts from `main`, as for R1.

### R3: A revision of a draft is a new commit on the draft's branch, on top of what that branch holds

This holds when the branch is only on the remote, or the local one is behind it. No second branch and no second pull request is made for the draft.

### R4: A revision runs neither `asdlc spec new` nor `asdlc plan new`

A draft that is only on the remote is why: from `main`, the command would make a new local branch and write an empty template beside the draft.

### R5: A revision is shown in the conversation and accepted by the person before anything is committed or pushed

### R6: The two skills never merge or approve a revision

### R7: When `asdlc document check` reports a finding that the revision's branch may not fix, the pull request names the finding

See C3.

### R8: Each of the two skills has an eval case where it must revise an accepted document

## Design

The two skills learn a second way in. The `asdlc` commands do not change.

- **Which way.** `plugins/asdlc/skills/generating-a-spec/SKILL.md` and `plugins/asdlc/skills/generating-a-plan/SKILL.md` each say, before step 1, how to tell a first document from a revision. The skill runs `git fetch` when there is a remote, then looks for the document on `main` and for its branch, local and on the remote. With neither, it is a first document, and step 1 runs as it does today.
- **An accepted document.** `asdlc branch new spec/<slug>`, or `plan/<slug>`, makes the branch from `main`. `branch check` already allows a change to that one file on that branch.
- **A branch that is there already.** `branch new` refuses it. What the skill then does is C1. The design follows what C1 proposes.
- **A draft.** `git switch` to the draft's branch, which makes the local branch from the remote's when there is only that one, then bring it up to the remote's with `git pull --ff-only`. When that fails, the skill stops and says so. It never forces a push.
- **The rest.** The skill edits the file and leaves its frontmatter alone. It then checks, shows, commits and pushes as for a first document. A pull request that is already open for the branch takes the new commit, and otherwise the skill opens one.
- **Where the checkout is.** The intent's third outcome, that a refused `spec new` or `plan new` leaves the checkout where it was, is `refused-new-keeps-the-checkout.R1`. That spec is accepted and, when this one was written, not built. No requirement here repeats it, and this work changes nothing in `src/asdlc/cli.py`.
- **Evals.** Two new cases under `plugins/asdlc/evals/` (new), one for each skill, tagged with the skill's name and `acts`. Each scaffold puts an accepted document on `main`, and a pattern grader checks that the document holds the change and that no `new` command ran.
- **A task's own plan** is not covered. See C2.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A first spec or plan is started as it is now. | Step 1 of the two skills is unchanged for a document that is neither on `main` nor on a branch, and the commands do not change. |
| `asdlc spec new` and `asdlc plan new` never overwrite a document that exists. | The commands do not change: they refuse a file that is there. R4 keeps a revision from running them. |

## Open questions from intent

### Q1: Should a merged local branch left over from the first version be removed, reused or refused when a document is revised?
- answer: carried

Carried to C1.

### Q2: Does the same apply to a task's own plan, started with `asdlc plan new <slug>/<task>`?
- answer: carried

Carried to C2.

## Areas of concern

### C1: What happens to a merged local branch left over from the first version has not been decided
- owner: Bruk Habtu

`asdlc branch new` refuses a branch that exists. Switching to the old branch instead would revise the text as it was when that branch was last used, which may not be what `main` holds now.

Proposed, and what the design says: do what `generating-tasks` does for a leftover `tasks/<slug>`. When `main` holds every commit of the branch, delete it with `git branch -d` and make it again. Otherwise stop and say that the branch holds commits `main` does not. The other choices are to reuse it, brought up to `main`, or always to refuse and leave the deleting to the person. A branch that was squash-merged reads as holding commits `main` does not, so it is refused under the proposal.

### C2: Whether a task's own plan is revised the same way has not been decided
- owner: Bruk Habtu

A task's own plan is written on `task/<slug>/<task>`, which also holds the task's code, so there is no branch that holds the plan alone and R2 cannot apply as written. `generating-a-plan` does not describe a task's plan, and `building-a-task` does.

Proposed: leave it out of this work. It is edited on the task's branch, and nothing here changes `building-a-task`.

### C3: A revision can fail `asdlc document check` in a way its branch may not fix
- owner: Bruk Habtu

The intent wants a revised spec or plan on a branch of its own, and that branch may change only the one document. `document check` wants every requirement in force on a step of the plan, and a task cut from every step of a plan that has tasks. So a requirement added to a spec that has a plan, or a step added to a plan that has tasks, fails the check until another branch is merged. This repository's CI runs the check, so the revision's pull request fails it. This was read in `src/asdlc/domain/lint.py` and not run.

Proposed: the skill makes the revision, changes no other document, and names the finding in the pull request (R7), so the person merging decides. The other choices are to change the check, or to let such a branch change both documents. Both are outside this intent.

### C4: Revising an accepted document leaves what was built from the old text as it is
- owner: Bruk Habtu

A plan is written from a spec, and tasks are cut from a plan. A revision changes neither, and a task that reads as done stays done when the requirement it delivered is reworded. A requirement's id is also what other documents refer to, so renumbering or removing one changes what those references mean.

Proposed: the skill keeps every requirement's and step's number, and the pull request says which plan or tasks were written from the old text.

### C5: A revision of an accepted spec cannot change its `policies`
- owner: Bruk Habtu

`asdlc spec set` refuses a spec that is on `main` (`policies-in-specs.R6`), and a skill may not type frontmatter. A revision that brings a spec under another policy cannot record it.

Proposed: leave the list as it is, and say in the pull request which policy it lacks.
