---
kind: plan
---
# Plan: No test pushes a marked change through the push hook

## Files that change

- tests/test_cli.py

## Order of work

### Step 1: A test that pushes a marked change through the push hook
- delivers: R1, R2, R3

Add one test to `tests/test_cli.py`, beside `test_the_guard_hook_refuses_a_push_the_guard_denies`, for example `test_the_guard_hook_lets_a_marked_change_be_pushed`. Change no file under `src/`.

The test takes the `repository` fixture of `tests/conftest.py`, whose `main` holds `intent/claims/intent.md`. It uses the file's `git` helper to switch to a new branch `archive/claims`, remove `intent/claims/intent.md` and commit. It then calls `guard_hook(repository, "git push origin archive/claims")` and asserts that the result is `{}`, which means `asdlc hook run guard` printed nothing.

That removal is the branch's only change, and the verdict `guard` in `src/asdlc/domain/guard.py` gives it is `MARK`. `_guard_hook` in `src/asdlc/cli.py` refuses only the rulings whose verdict is `DENY`, so the test passes on the code as it is.

## Risks

- The test expects no output, and `_guard_hook` also prints nothing when it returns early, for example for a command it does not read as a push. The test is only worth having if it fails on the mutation under Proof, so run that before calling the step done.
- The spec has no areas of concern.

## Proof

- R1: with `ruling.verdict is Verdict.DENY` changed to `ruling.verdict is not Verdict.ALLOW` in `_guard_hook`, `uv run pytest tests/test_cli.py -k marked_change_be_pushed` fails, and so `just check` fails. Undo the change afterwards.
- R2: with the code as it is, the same command passes, and `just check` exits zero.
- R3: `git diff --name-only origin/main...HEAD -- src/` on the branch that builds the step prints nothing.
