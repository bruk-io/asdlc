---
kind: task
step: 4
delivers: [R3]
depends: [03-pull-request-measures]
size: 2
---
# Task: Show what a measure came from

## What to build

Step 4 of the plan: `asdlc measure show <name>`, and `--since <date>` on both measure commands.

It is a 2: the values already hold what they were worked from.

## Done when

- `measure show` prints the changes behind a value, and exits 3 for an unknown name.
- `--since` limits both commands.
- `just check` passes.
