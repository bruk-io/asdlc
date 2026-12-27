---
kind: task
step: 4
delivers: [R18]
size: 1
---
# Task: The policy indicators say they are not measured

## What to build

Step 4 of the plan. It needs no other task.

- `src/asdlc/domain/measures.py`: change the text of `_NO_POLICY` from "no policy skills" to "policy skills are not measured yet". It is the reason for the `policy-to-skill` and `policy-findings` rows. Neither indicator gains a number.
- `tests/domain/test_measures.py`: assert that reason for both.

## Done when

- `tests/domain/test_measures.py` asserts the new reason for `policy-to-skill` and `policy-findings`.
- `uv run asdlc measure list` prints "policy skills are not measured yet" for both, and no number for either.
- `just check` passes.
