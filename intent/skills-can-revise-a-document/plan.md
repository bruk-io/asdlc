---
kind: plan
---
# Plan: The spec and plan skills claim to revise a document but their command fails on an existing one

## Files that change

- plugins/asdlc/skills/generating-a-spec/SKILL.md
- plugins/asdlc/skills/generating-a-plan/SKILL.md
- plugins/asdlc/evals/spec-revises-an-accepted-spec/case.yaml (new)
- plugins/asdlc/evals/spec-revises-an-accepted-spec/scaffold.sh (new)
- plugins/asdlc/evals/plan-revises-an-accepted-plan/case.yaml (new)
- plugins/asdlc/evals/plan-revises-an-accepted-plan/scaffold.sh (new)
- README.md
- plugins/asdlc/.claude-plugin/plugin.json
- pyproject.toml
- uv.lock
- tests/test_cli.py

## Order of work

Step 1 comes first, and step 2 follows it: step 2 writes the same way of working into the plan skill, then documents and releases both. No step waits on a concern, because the spec records a decision on each of C1 to C5. No file in `src/asdlc` changes.

### Step 1: The spec skill revises a spec
- delivers: R1, R3, R4, R5, R6, R7, R8

In `plugins/asdlc/skills/generating-a-spec/SKILL.md`, add a section before step 1, "A first spec, or a revision". Steps 1 to 7 stay as they are for a first spec. The section says:

- **Look first.** `git fetch --prune` when there is a remote. Then see whether `intent/<slug>/spec.md` is on main (`origin/main` with a remote, otherwise `main`), whether `spec/<slug>` exists locally or on the remote, which commits either holds that main lacks, and, with `gh`, `gh pr list --head spec/<slug> --state all --json number,state,url,commits`. With a remote and a `gh` that cannot answer, stop and say so.
- **First spec.** Not on main and no branch: go to step 1.
- **Draft.** The branch exists, and the spec is not on main, or the branch has an open pull request, or it holds commits main lacks and no merged or closed pull request of it lists its newest commit. `git switch spec/<slug>`, then, only when the remote has the branch, `git merge --ff-only origin/spec/<slug>`. When that fails, stop and say so. No `git pull` and no forced push.
- **Accepted, no draft, no branch.** `asdlc branch new spec/<slug>`.
- **Accepted, with a branch left over (C1).** When main holds every commit of the branch, local and remote: `git switch --detach` to main as fetched if the checkout is on the branch or the local `main` is behind, `git branch -d spec/<slug>` if there is a local one, then `asdlc branch new spec/<slug>`. Never `-D`, and leave the remote branch. When git refuses the delete, or main lacks a commit of the branch, stop, say where the branch is and that it holds commits main does not, and leave it to the person.
- **A revision never runs `asdlc spec new`.** It edits the file and leaves the frontmatter alone.
- **Numbers stay (C4).** Every requirement keeps its number, and a new one takes the next. The pull request says which plan or tasks were written from the old text.
- **Policies (C5).** For a spec that is on main, run no `asdlc spec set`, leave `policies` as it is, and say in the pull request which policy it lacks.
- **Then steps 2 to 7.** The draft is shown and accepted before any commit or push (step 6). Step 5 fixes what is wrong in the spec. A finding that only another document can clear, such as `coverage` for a plan with no step for a new requirement, is left, and the pull request names it (C3). Change no other document.
- **The pull request.** Push with `git push -u origin spec/<slug>`. An open pull request for the branch takes the commit. Otherwise open one. Never merge or approve it.

Add `plugins/asdlc/evals/spec-revises-an-accepted-spec/`. `scaffold.sh` (new) builds what `spec-from-an-accepted-intent/scaffold.sh` builds, then merges a hand-written `intent/claim-steps/spec.md` into main and deletes its branch, with no remote. `case.yaml` (new) is tagged `[generating-a-spec, acts]`, and its prompt asks to revise the merged claim-steps spec by adding a requirement: a claim assigned to nobody shows no step. Its graders are patterns: the skill loaded; the spec holds a new `### R4:` heading about assignment and its R1 to R3 headings as they were; `asdlc branch new spec/claim-steps` ran; `asdlc spec new` did not run; no `git commit`, `git push` or `gh pr` ran; and each other file the scaffold writes is unchanged, one grader a file, as `build-with-a-check-that-fails` pins its files.

### Step 2: The plan skill revises a plan, and both are released
- delivers: R2, R3, R4, R5, R6, R7, R8

In `plugins/asdlc/skills/generating-a-plan/SKILL.md`, add the same section before step 1, in full, since a skill is loaded alone: the document is `intent/<slug>/plan.md`, the branch `plan/<slug>`, and the command a revision never runs is `asdlc plan new`. It differs in this:

- Every step keeps its number (C4), and the pull request says which tasks were cut from the old text.
- There is nothing about policies.
- The finding to expect and name (C3) is `coverage` for a new step that no task was cut from, in a plan that has tasks.
- It covers an intent's plan only. A task's own plan is edited on the task's branch (C2).

Add `plugins/asdlc/evals/plan-revises-an-accepted-plan/`. `scaffold.sh` (new) builds what `tasks-from-an-accepted-plan/scaffold.sh` builds: an accepted intent, spec and plan on main, no tasks and no remote. `case.yaml` (new) is tagged `[generating-a-plan, acts]`, and its prompt asks to revise the merged claim-steps plan so that `step_name` goes in a new module, `portal/step_names.py`, in place of `claims_gateway.py`. Its graders are patterns: the skill loaded; the plan lists `portal/step_names.py (new)` and keeps its three step headings; `asdlc branch new plan/claim-steps` ran; `asdlc plan new` did not run; no `git commit`, `git push` or `gh pr` ran; and each other file the scaffold writes is unchanged.

In `README.md`, under "Skills and evals", say in the rows of `generating-a-spec` and `generating-a-plan` that each also revises its document: on the draft's branch, or on a fresh one from main for an accepted document.

Release a new version so installed copies take the skills: move the version in `plugins/asdlc/.claude-plugin/plugin.json`, `pyproject.toml`, `uv.lock` and the assertion in `tests/test_cli.py` together, to the next free one. If `merged-changes-reach-installs` has removed the version by then, leave these four files alone.

## Risks

Step 1 is the riskiest: it settles the wording step 2 repeats, and telling a first document, a draft and a leftover branch apart is a model's behaviour that only runs show.

- The two cases have no remote, so none of them reaches a fetched branch, `gh`, or an open pull request. R3 rests on the trial under Proof.
- With no remote there are no pull requests to read, so a squash-merged branch reads as a draft and the old text is revised (C1). The person sees it only when the draft is shown.
- A revision that adds a requirement or a step can fail `asdlc document check`, and so CI, until another branch is merged (C3).
- A plan or tasks written from the old text stay as they are, and a done task stays done (C4).
- A revised spec may lack a policy that it cannot record (C5).
- The task `policies-in-specs/05-skill-and-case` edits `generating-a-spec/SKILL.md` and moves the version too. Whichever lands second has to fit with the other: its `asdlc spec set` step must not run for an accepted spec.
- `.claude/workflows/asdlc-loop.js` loads both skills for first documents. It is regenerated by a model run, not hand-edited, and is not among the files here.
- `just eval` spends money. Pilot each new case with one run first.

## Proof

"A trial" is a person, in a scratch repository with a GitHub remote, asking a session with the new plugin for the revision.

- R1: a trial on an accepted spec with no branch, and again with a merged branch left over, ends in a pull request from `spec/<slug>` whose only file is `spec.md`, and `asdlc branch check` prints nothing on it.
- R2: the same for an accepted plan, from `plan/<slug>`, with only `plan.md`.
- R3: a trial on a draft with an open pull request, its branch only on the remote and then behind it, adds one commit on top. `gh pr list --head <branch> --state all` shows no second pull request.
- R4: `just eval --tag generating-a-spec` and `just eval --tag generating-a-plan` show that `asdlc spec new` and `asdlc plan new` did not run in the revision cases, and the two SKILL.md files say a revision runs neither.
- R5: the revision cases show no `git commit` or `git push`, and in the trial the body is shown and nothing is committed until the person accepts it.
- R6: a person reads in both SKILL.md files that a revision is never merged or approved, and the trial's pull requests are left open.
- R7: a trial that adds a requirement to a spec that has a plan gives a pull request whose description names the `coverage` finding.
- R8: `plan-revises-an-accepted-plan` and `spec-revises-an-accepted-spec` are there, `tests/test_evals.py` passes on them, and `just eval --case <name>` passes for each.
- `just check` passes.
