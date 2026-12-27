---
kind: task
step: 5
delivers: [R9, R10]
depends: [03-pull-request-measures]
size: 3
---
# Task: Eval cases: read, write and list

## What to build

Step 5 of the plan: `src/asdlc/domain/evals.py` (new), `asdlc eval new <name> --pr <number>` and `asdlc eval list`, with cases at `.asdlc/evals/<name>.toml`.

It is a 3: the one care is writing TOML that reads back.

## Done when

- A case holds prompt, from, checks, may_change and grading, and a written case reads back the same, a many-line prompt included.
- `eval new` fills them from a merged pull request as the spec's Design says.
- `just check` passes.
