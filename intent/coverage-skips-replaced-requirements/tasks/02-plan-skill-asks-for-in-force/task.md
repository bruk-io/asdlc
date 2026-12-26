---
kind: task
step: 2
delivers: [R1, R5]
depends: [01-check-only-requirements-in-force]
size: 1
---
# Task: Ask a plan's steps and proof for the requirements in force

## What to build

Step 2 of the plan. In `plugins/asdlc/skills/generating-a-plan/SKILL.md`:

- In "Read what is accepted", say how to tell which of the spec's requirements are in force: run `asdlc requirement list`, without `--all`, and take the ids that start with `<slug>.`. A requirement it does not list was replaced or retired, or its intent is closed.
- Under "Order of work", the line "Every requirement in the spec is on some step's `- delivers:` line." asks this of every requirement of the spec that is in force.
- The "Proof" line asks for a check for each requirement of the spec that is in force, by its id.
- In "Check it", "every requirement is delivered" becomes "every requirement in force is delivered".

The skill's frontmatter allows `Bash(asdlc *)` already, so it needs no change.

It depends on task 01 because a plan written this way leaves out ended requirements, which `asdlc document check` reports until task 01 is on `main`.

## Done when

- "Read what is accepted" says `asdlc requirement list`, without `--all`, shows which of the spec's requirements are in force.
- "Order of work" and "Check it" both ask for the requirements in force to be delivered.
- The "Proof" line asks for a check for each requirement in force.
- The skill's frontmatter is unchanged.
- `just check` exits zero.
