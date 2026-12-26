---
kind: plan
---
# Plan: No test covers the merge hook's wiring of push destination and per-repository filtering

## Files that change

- src/asdlc/domain/merge.py
- src/asdlc/cli.py
- tests/domain/test_merge.py
- tests/test_cli.py

## Order of work

### Step 1: test that the merge hook reads a folder's push destination
- delivers: R1

In `tests/test_cli.py`, beside `test_a_merge_is_refused_until_the_session_has_a_grant`, add a test that uses the `remote` and `tmp_path_factory` fixtures and `monkeypatch`. Set `CLAUDE_PLUGIN_DATA` to a new temporary folder, so there is no grant. In the clone, run `git config push.default upstream` and `git switch -c work --track origin/main` with the `git` helper the file already imports. Give `_merge_hook(_bash("git push", remote))` and expect `deny` in what it prints.

No source changes in this step. Then, by hand, make `_where` in `src/asdlc/cli.py` hand `Checkout` an empty string in place of `git.push_destination(root)`, see the new test fail, and put the code back.

### Step 2: move the folder filter into `acts` and test it
- delivers: R2, R3

In `src/asdlc/domain/merge.py`, make `acts` skip a part whose folder `where` does not hold, before it calls `act` or `_switched`, so the part is neither judged nor followed for a branch switch. Say so in its docstring. In `src/asdlc/cli.py`, make `_merge_hook` call `acts(found, where)` with every part. Leave `_where`, the early return when `where` is empty, and the `(Act.MERGE,)` branch for a call with no command as they are.

In `tests/domain/test_merge.py`, add a test on plain data: take `parts("git status && cd /other && git push origin main")`, give `line_acts` a `where` that holds only the folder `""`, as `{"": Checkout("/r", "task/x", "")}`, and expect `()`.

Then, by hand, take the skip out of `acts`, see the new test fail, and put it back. Run `just check`.

## Risks

- Step 2 is the riskiest, because it changes source that decides what is refused. A skip written wrongly would let a merge or a push through. The existing tests of the hook in `tests/test_gate.py`, `tests/test_cli.py` and `tests/domain/test_merge.py` are the guard against that, and stay as they are.
- C1: both cases were run once, in a throwaway test on real git, while this plan was written, with `main` at 3aa29ba. The bare `git push` was refused and the push after `cd` was let through, so both new tests are expected to pass on unchanged behaviour. If one fails, stop and take it back to the intent's author, as C1 records.

## Proof

- R1: the new test in `tests/test_cli.py` passes, and fails when `_where` hands an empty destination.
- R2: the new test in `tests/domain/test_merge.py` passes, and fails when `acts` judges every part.
- R3: `just check` exits zero, with no existing test changed.
