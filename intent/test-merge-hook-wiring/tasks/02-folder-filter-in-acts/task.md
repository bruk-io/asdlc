---
kind: task
step: 2
delivers: [R2, R3]
size: 2
---
# Task: Move the merge hook's folder filter into acts and test it

## What to build

Step 2 of the plan. The merge hook judges only the parts of a command whose folder is in a repository that uses asdlc. `_merge_hook` in `src/asdlc/cli.py` does that filtering itself and no test covers it. Move the filter into `acts` in `src/asdlc/domain/merge.py`, where it can be tested on plain data.

In `acts`, skip a part whose folder `where` does not hold, before it calls `act` or `_switched`, so the part is neither judged nor followed for a branch switch. Say so in its docstring. In `_merge_hook`, call `acts(found, where)` with every part. Leave `_where`, the early return when `where` is empty, and the `(Act.MERGE,)` branch for a call with no command as they are.

In `tests/domain/test_merge.py`, add a test on plain data: take `parts("git status && cd /other && git push origin main")`, give `line_acts` (the file's name for `acts`) a `where` that holds only the folder `""`, as `{"": Checkout("/r", "task/x", "")}`, and expect `()`.

Then, by hand, take the skip out of `acts`, see the new test fail, and put it back.

This changes code that decides what is refused: a skip written wrongly would let a merge or a push through. The existing tests of the hook in `tests/test_gate.py`, `tests/test_cli.py` and `tests/domain/test_merge.py` guard against that and stay as they are. If the new test fails with the hook's behaviour unchanged, stop there and take it back to the intent's author, as C1 in the spec records.

## Done when

- `acts` neither judges nor follows for a branch switch a part whose folder `where` does not hold, and its docstring says so.
- `_merge_hook` passes `acts` every part.
- A test in `tests/domain/test_merge.py` expects `()` for a push to `main` after a `cd` into a folder `where` does not hold.
- The new test fails when `acts` judges every part, and passes with the skip put back.
- The merge hook refuses and lets through the same commands as before, and no existing test is changed.
- `just check` exits zero.
