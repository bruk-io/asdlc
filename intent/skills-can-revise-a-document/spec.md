---
kind: spec
---
# Spec: The spec and plan skills claim to revise a document but their command fails on an existing one

## Requirements

In these requirements, "the two skills" are `generating-a-spec` and `generating-a-plan`, and "the document" is an intent's `spec.md` or its `plan.md`. A document is "accepted" when it is on the remote's `main`, or on the local `main` when there is no remote. A "draft" is a version of the document on its own branch that has not been merged. It is either a first document that is not accepted, or an unmerged revision of an accepted one: its branch has an open pull request, or holds commits `main` lacks that are not left over from a merged or closed pull request.

### R1: A revision of an accepted spec that has no draft is a pull request from `spec/<slug>` that changes only that `spec.md`

The branch starts from `main`, so the text revised is the accepted one. A branch left over from an earlier pass is C1.

### R2: A revision of an accepted plan that has no draft is a pull request from `plan/<slug>` that changes only that `plan.md`

The branch starts from `main`, as for R1.

### R3: A revision of a draft, an unmerged revision included, is a new commit on the draft's branch, on top of what that branch holds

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

- **Which way.** `plugins/asdlc/skills/generating-a-spec/SKILL.md` and `plugins/asdlc/skills/generating-a-plan/SKILL.md` each say, before step 1, how to tell a first document from a revision. The skill runs `git fetch --prune` when there is a remote, then looks for the document on `main`, for its branch, local and on the remote, for commits on either that `main` lacks, and, with `gh`, for the branch's pull requests. With no document on `main` and no branch, it is a first document, and step 1 runs as it does today. When there is a remote and `gh` cannot answer, the skill stops and says so.
- **A draft.** The skill takes this way when the branch is there, local or on the remote, and one of these holds: the document is not on `main`; the branch has an open pull request; or the branch holds commits `main` lacks and no merged or closed pull request of it lists its newest commit. So an open revision is revised here, although an older version of the document is on `main`.
- **Getting onto a draft.** `git switch <branch>`, which makes the local branch from the remote's when there is only that one. Then, only when the remote has the branch, `git merge --ff-only origin/<branch>`. Otherwise the local branch is used as it is: the draft was never pushed, or there is no remote. A plain `git pull` is not used, because a branch that `spec new` or `plan new` made tracks `origin/main` and not its own remote branch. When the merge fails, the skill stops and says so. It never forces a push.
- **An accepted document with no draft.** With no branch, local or on the remote, `asdlc branch new spec/<slug>`, or `plan/<slug>`, makes it from `main`. `branch check` already allows a change to that one file on that branch.
- **A branch left over.** The document is on `main`, the branch is there, and it is not a draft. `branch new` refuses a local branch and does not look at the remote, so the skill looks at both before it runs it. What it does then is C1. The design follows what C1 proposes.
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

### C1: What happens to a branch left over from an earlier pass has not been decided
- owner: Bruk Habtu

The branch may be local, on the remote, or both. `asdlc branch new` refuses a local branch that exists. It does not look at the remote, so for a branch that is only there it makes a second one from `main`, and the push is rejected if the remote's holds commits `main` lacks. Switching to the old branch instead would revise the text as it was when that branch was last used, which may not be what `main` holds now.

Proposed, and what the design says, for a document on `main` whose branch is not a draft:

- When `main` holds every commit of the branch, local and remote, delete the local one, if there is one, with `git branch -d`, after `git switch --detach` to that `main` when the checkout is on the branch or the local `main` is behind, and make it again with `asdlc branch new`. A remote branch left this way needs nothing: the new branch starts from a `main` that holds its commits, so the push moves it forward. When git refuses the delete, stop and say so.
- Otherwise, stop, say that the branch, naming where it is, holds commits `main` does not, and leave it to the person. This covers a branch that was squash-merged and not deleted, and a revision whose pull request was closed.

The other choices are to reuse the branch, brought up to `main`, or always to refuse and leave the deleting to the person. With no remote there are no pull requests to read, so a squash-merged branch reads as a draft, and the revision goes on top of its old text. The person sees that only when the revision is shown (R5).

**Decided 2026-12-25 by an agent in the owner's place:** as proposed. A branch is deleted only with `git branch -d`, and only when `main` holds every commit of it, local and remote. Anything else stops and is left to the person. The checkout is first moved off it, to `main` as fetched, since git refuses to delete the branch it is on.

Not taken: reusing the old branch, or always refusing and leaving the deleting to the person.

### C2: Whether a task's own plan is revised the same way has not been decided
- owner: Bruk Habtu

A task's own plan is written on `task/<slug>/<task>`, which also holds the task's code, so there is no branch that holds the plan alone and R2 cannot apply as written. `generating-a-plan` does not describe a task's plan, and `building-a-task` does.

Proposed: leave it out of this work. It is edited on the task's branch, and nothing here changes `building-a-task`.

**Decided 2026-12-25 by an agent in the owner's place:** leave a task's own plan out of this work. It is edited on the task's branch.

Not taken: a way to revise it through these two skills.

### C3: A revision can fail `asdlc document check` in a way its branch may not fix
- owner: Bruk Habtu

The intent wants a revised spec or plan on a branch of its own, and that branch may change only the one document. `document check` wants every requirement in force on a step of the plan, and a task cut from every step of a plan that has tasks. So a requirement added to a spec that has a plan, or a step added to a plan that has tasks, fails the check until another branch is merged. This repository's CI runs the check, so the revision's pull request fails it. This was read in `src/asdlc/domain/lint.py` and not run.

Proposed: the skill makes the revision, changes no other document, and names the finding in the pull request (R7), so the person merging decides. The other choices are to change the check, or to let such a branch change both documents. Both are outside this intent.

**Decided 2026-12-25 by an agent in the owner's place:** as proposed. The revision changes one document, and the pull request names the finding (R7). The check and CI stay as they are, so the pull request fails them until the other branch is merged, and a person decides.

Not taken: changing `document check`, or letting such a branch change both documents.

### C4: Revising an accepted document leaves what was built from the old text as it is
- owner: Bruk Habtu

A plan is written from a spec, and tasks are cut from a plan. A revision changes neither, and a task that reads as done stays done when the requirement it delivered is reworded. A requirement's id is also what other documents refer to, so renumbering or removing one changes what those references mean.

Proposed: the skill keeps every requirement's and step's number, and the pull request says which plan or tasks were written from the old text.

**Decided 2026-12-25 by an agent in the owner's place:** as proposed. Numbers are kept, and the pull request names the plan or tasks written from the old text.

Not taken: revising the plan and tasks in the same work.

### C5: A revision of an accepted spec cannot change its `policies`
- owner: Bruk Habtu

`asdlc spec set` refuses a spec that is on `main` (`policies-in-specs.R6`), and a skill may not type frontmatter. A revision that brings a spec under another policy cannot record it.

Proposed: leave the list as it is, and say in the pull request which policy it lacks.

**Decided 2026-12-25 by an agent in the owner's place:** leave `policies` as it is and say in the pull request which policy is lacking. `policies-in-specs.R6` is not loosened.

Not taken: letting `spec set` change an accepted spec.
