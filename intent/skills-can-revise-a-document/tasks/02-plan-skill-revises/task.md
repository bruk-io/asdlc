---
kind: task
step: 2
delivers: [R2, R3, R4, R5, R6, R7, R8]
depends: [01-spec-skill-revises]
size: 3
---
# Task: The plan skill revises a plan, and both are released

## What to build

Step 2 of `intent/skills-can-revise-a-document/plan.md`: teach `generating-a-plan` to revise a plan, then document and release both skills. It depends on `01-spec-skill-revises`, whose section in `plugins/asdlc/skills/generating-a-spec/SKILL.md` settles the wording repeated here. No file in `src/asdlc` changes.

**The skill.** In `plugins/asdlc/skills/generating-a-plan/SKILL.md`, add the same section before step 1, in full, since a skill is loaded alone: the document is `intent/<slug>/plan.md`, the branch `plan/<slug>`, and the command a revision never runs is `asdlc plan new`. It differs in this:

- Every step keeps its number (the spec's C4), and the pull request says which tasks were cut from the old text.
- There is nothing about policies.
- The finding to expect and name (C3) is `coverage` for a new step that no task was cut from, in a plan that has tasks.
- It covers an intent's plan only. A task's own plan is edited on the task's branch (C2).

**The case.** Add `plugins/asdlc/evals/plan-revises-an-accepted-plan/`.

- `scaffold.sh` builds what `plugins/asdlc/evals/tasks-from-an-accepted-plan/scaffold.sh` builds: an accepted intent, spec and plan on main, no tasks and no remote.
- `case.yaml` is tagged `[generating-a-plan, acts]`. Its prompt asks to revise the merged claim-steps plan so that `step_name` goes in a new module, `portal/step_names.py`, in place of `claims_gateway.py`. Its graders are patterns: the skill loaded; the plan lists `portal/step_names.py (new)` and keeps its three step headings; `asdlc branch new plan/claim-steps` ran; `asdlc plan new` did not run; no `git commit`, `git push` or `gh pr` ran; and each other file the scaffold writes is unchanged.

**The README.** In `README.md`, under "Skills and evals", say in the rows of `generating-a-spec` and `generating-a-plan` that each also revises its document: on the draft's branch, or on a fresh one from main for an accepted document.

**The release.** So installed copies take the skills, move the version in `plugins/asdlc/.claude-plugin/plugin.json`, `pyproject.toml`, `uv.lock` and the assertion in `tests/test_cli.py` (`test_version_prints_the_version_alone`) together, to the next free one. If `merged-changes-reach-installs` has removed the version by then, leave these four files alone.

**Trials.** The plan's Proof for R1, R2, R3, R5 and R7 includes trials a person runs in a scratch repository with a GitHub remote. The eval cases have no remote and do not reach them.

## Done when

- `generating-a-plan/SKILL.md` has the section before step 1, in full, with the differences listed above.
- The skill says a revision never runs `asdlc plan new` and is never merged or approved.
- `plugins/asdlc/evals/plan-revises-an-accepted-plan/` holds `case.yaml` and `scaffold.sh` as described, and `tests/test_evals.py` passes on it.
- `just eval --case plan-revises-an-accepted-plan` passes. It spends money, so pilot it first with `--runs 1 --ablation none`.
- The two README rows say each skill also revises its document.
- The version is the same, and newer, in the four files, or all four are left alone because the version has been removed.
- The pull request lists the plan's trials and says which a person has run.
- `just check` passes.
