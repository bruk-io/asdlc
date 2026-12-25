---
kind: task
step: 1
delivers: [R1, R3, R4, R5, R6, R7, R8]
size: 3
---
# Task: The spec skill revises a spec

## What to build

Step 1 of `intent/skills-can-revise-a-document/plan.md`: teach `generating-a-spec` to revise a spec that exists. No file in `src/asdlc` changes.

**The skill.** In `plugins/asdlc/skills/generating-a-spec/SKILL.md`, add a section before step 1, "A first spec, or a revision". The steps already there stay as they are for a first spec. The section says:

- Look first. Run `git fetch --prune` when there is a remote. Then see whether `intent/<slug>/spec.md` is on main (`origin/main` with a remote, otherwise `main`), whether `spec/<slug>` exists locally or on the remote, which commits either holds that main lacks, and, with `gh`, `gh pr list --head spec/<slug> --state all --json number,state,url,commits`. With a remote and a `gh` that cannot answer, stop and say so.
- First spec (not on main and no branch): go to step 1.
- Draft (the branch exists, and the spec is not on main, or the branch has an open pull request, or it holds commits main lacks and no merged or closed pull request of it lists its newest commit): `git switch spec/<slug>`, then, only when the remote has the branch, `git merge --ff-only origin/spec/<slug>`. When that fails, stop and say so. No `git pull` and no forced push.
- Accepted, no draft, no branch: `asdlc branch new spec/<slug>`.
- Accepted, with a branch left over (the spec's C1): when main holds every commit of the branch, local and remote, run `git switch --detach` to main as fetched if the checkout is on the branch or the local `main` is behind, then `git branch -d spec/<slug>` if there is a local one, then `asdlc branch new spec/<slug>`. Never `-D`, and leave the remote branch. When git refuses the delete, or main lacks a commit of the branch, stop, say where the branch is and that it holds commits main does not, and leave it to the person.
- A revision never runs `asdlc spec new`. It edits the file and leaves the frontmatter alone.
- Every requirement keeps its number and a new one takes the next (C4). The pull request says which plan or tasks were written from the old text.
- For a spec that is on main, run no `asdlc spec set`, leave `policies` as it is, and say in the pull request which policy it lacks (C5).
- Then the skill's steps from 2 on. The draft is shown and accepted before any commit or push. The check step fixes what is wrong in the spec. A finding that only another document can clear, such as `coverage` for a plan with no step for a new requirement, is left, and the pull request names it (C3). Change no other document.
- The pull request: push with `git push -u origin spec/<slug>`. An open pull request for the branch takes the commit; otherwise open one. Never merge or approve it.

The task `policies-in-specs/05-skill-and-case` edits the same file. Whichever lands second has to fit with the other: its `asdlc spec set` step must not run for an accepted spec.

**The case.** Add `plugins/asdlc/evals/spec-revises-an-accepted-spec/`.

- `scaffold.sh` builds what `plugins/asdlc/evals/spec-from-an-accepted-intent/scaffold.sh` builds, then merges a hand-written `intent/claim-steps/spec.md`, with requirements R1 to R3, into main and deletes its branch. No remote.
- `case.yaml` is tagged `[generating-a-spec, acts]`. Its prompt asks to revise the merged claim-steps spec by adding a requirement: a claim assigned to nobody shows no step. Its graders are patterns: the skill loaded; the spec holds a new `### R4:` heading about assignment and its R1 to R3 headings as they were; `asdlc branch new spec/claim-steps` ran; `asdlc spec new` did not run; no `git commit`, `git push` or `gh pr` ran; and each other file the scaffold writes is unchanged, one grader a file, as `plugins/asdlc/evals/build-with-a-check-that-fails/case.yaml` pins its files.

## Done when

- `generating-a-spec/SKILL.md` has the section "A first spec, or a revision" before step 1, and it covers every point listed above.
- The steps already in the skill are unchanged for a first spec.
- The skill says a revision never runs `asdlc spec new` and is never merged or approved.
- `plugins/asdlc/evals/spec-revises-an-accepted-spec/` holds `case.yaml` and `scaffold.sh` as described, and `tests/test_evals.py` passes on it.
- `just eval --case spec-revises-an-accepted-spec` passes. It spends money, so pilot it first with `--runs 1 --ablation none`.
- `just check` passes.
