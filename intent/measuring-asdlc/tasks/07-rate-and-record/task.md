---
kind: task
step: 7
delivers: [R13, R14, R15]
depends: [06-run-a-case]
size: 3
---
# Task: The pass rate and the record of runs

## What to build

Step 7 of the plan: the record `.asdlc/eval-results.jsonl`, ignored by git, the pass rate and threshold in `eval start`, `asdlc eval show`, and the eval pass rate in `measure list`.

It is a 3.

## Done when

- Each run is recorded with date, model, plugin version, cost and results.
- `eval start` exits 1 under the threshold, every case by default.
- `eval show` and `measure list` read the record.
- `just check` passes.
