---
kind: plan
---
# Plan: A plan need not deliver a requirement that has been replaced

## Files that change

- src/asdlc/domain/lint.py
- plugins/asdlc/skills/generating-a-plan/SKILL.md
- tests/domain/test_lint.py

## Order of work

### Step 1: Ask a plan to deliver only the requirements in force
- delivers: R2, R3, R4

In `src/asdlc/domain/lint.py`, change the loop over `plans` in `lint` that reports `no step delivers <id>`. It goes through the ids in `known` alone today. Take each `Requirement` in `known` with its id, and report it only when its `standing` is `Standing.IN_FORCE`, it belongs to the plan's intent and no step delivers it. Import `Standing` beside `requirements` from `asdlc.domain.requirements`. `requirements()` in that file already works the standing out from every spec and `closed.md`, so nothing more is read.

Leave two things as they are: the `delivers` rule, for plans and for tasks, which asks only that a named requirement is in some spec, and the `no task was cut from <step>` finding.

In `tests/domain/test_lint.py`, which already has `found()` and an intent `old` with `R1` and `R2`, add unit tests:

- a plan for `old` that delivers only `R1` is clean when a second intent's spec replaces `old.R2`, when a second intent's spec has `retires: [old.R2]`, and when `old` has a `closed.md` with a reason under `## Why`, this last one with a plan that delivers nothing;
- with three requirements in `old`'s spec, one of them replaced, a plan that leaves out both the replaced one and one still in force gets one `coverage` finding, and its message names the one in force;
- a plan and a task that deliver a replaced requirement are clean.

### Step 2: Ask the same of the plan skill
- delivers: R1, R5

In `plugins/asdlc/skills/generating-a-plan/SKILL.md`:

- In "Read what is accepted", say how to tell which of the spec's requirements are in force: run `asdlc requirement list`, without `--all`, and take the ids that start with `<slug>.`. A requirement it does not list was replaced or retired, or its intent is closed.
- In "Order of work", the line "Every requirement in the spec is on some step's `- delivers:` line." asks this of every requirement of the spec that is in force.
- The "Proof" line asks for a check for each requirement of the spec that is in force, by its id.
- In "Check it", "every requirement is delivered" becomes "every requirement in force is delivered".

The skill's frontmatter allows `Bash(asdlc *)` already, so it needs no change.

## Risks

- A wrong filter in step 1 could stop reporting a requirement that is still in force, which the intent's constraint forbids. Step 1 is the riskiest for that reason, and its test with one replaced and one missing requirement guards it.
- The check reads the files it is given, so on the branch that adds a replacing spec, the older plan may already leave the replaced requirement out. The spec's design accepts this.
- A session runs the copy of `asdlc` made when it started. Until a new session, `asdlc document check` can still report the old finding, and `uv run asdlc document check` runs the working tree.
- C1, the plan skill's proof covering requirements that have ended, is decided in the spec and built as R5 in step 2.

## Proof

- R1: a person reads "Order of work" and "Check it" in `plugins/asdlc/skills/generating-a-plan/SKILL.md`: both ask for the requirements in force, and "Read what is accepted" says `asdlc requirement list` shows which those are.
- R2: the tests of step 1 in `tests/domain/test_lint.py` for a replaced, a retired and a closed intent's requirement find nothing.
- R3: the test of step 1 that leaves out a requirement in force finds `no step delivers` for it, and `test_every_requirement_reaches_a_step_and_every_step_a_task` still passes.
- R4: the test of step 1 with a plan and a task that name a replaced requirement finds nothing.
- R5: a person reads the "Proof" line in `plugins/asdlc/skills/generating-a-plan/SKILL.md`: it asks for a check for each requirement in force.
- All of it: `just check` exits zero. `just eval --tag generating-a-plan` runs the skill's cases. It spends money, so a person decides whether to run it.
