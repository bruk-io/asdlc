---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 1
---
# Task: A test that pushes a marked change through the push hook

## What to build

Step 1 of `intent/test-marked-change-can-push/plan.md`: one test in `tests/test_cli.py`, beside `test_the_guard_hook_refuses_a_push_the_guard_denies`, for example `test_the_guard_hook_lets_a_marked_change_be_pushed`. Change no file under `src/`.

The test takes the `repository` fixture of `tests/conftest.py`, whose `main` holds `intent/claims/intent.md`. With the `git` helper that `tests/test_cli.py` already uses, it switches to a new branch `archive/claims`, removes `intent/claims/intent.md` and commits. It then calls `guard_hook(repository, "git push origin archive/claims")` and asserts that the result is `{}`, which means `asdlc hook run guard` printed nothing.

That removal is the branch's only change, and the verdict `guard` in `src/asdlc/domain/guard.py` gives it is `MARK`. `_guard_hook` in `src/asdlc/cli.py` refuses only the rulings whose verdict is `DENY`, so the test passes on the code as it is.

`_guard_hook` also prints nothing when it returns early, so the test is only worth having if it fails on the change named under "Done when". Run that before calling the task done, and undo the change afterwards.

## Done when

- A test in `tests/test_cli.py` pushes `archive/claims`, whose only change removes `intent/claims/intent.md`, through `guard_hook` and expects `{}`.
- With `ruling.verdict is Verdict.DENY` changed to `ruling.verdict is not Verdict.ALLOW` in `_guard_hook`, running that test with `uv run pytest tests/test_cli.py -k` fails.
- With the code as it is, the same test passes and `just check` exits zero.
- `git diff --name-only origin/main...HEAD -- src/` prints nothing.
