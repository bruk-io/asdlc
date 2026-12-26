---
kind: task
step: 2
delivers: [R3, R4, R7, R8]
depends: [01-branch-check-refuses]
size: 2
---
# Task: The hook before git push refuses when the diff fails

## What to build

Step 2 of the plan: refuse the push in the hook before `git push` when what the branch changed could not be worked out. Task 01 has `changed_since` in `src/asdlc/io/git.py` give the files and what git said when `git diff` failed, and adds `undiffed(branch, ref, said)` to `src/asdlc/domain/guard.py`.

- In `src/asdlc/presentation/hook.py`, add `unjudged_denial(reason: str) -> str`, which gives the deny JSON with a reason and no list of files, in the shape of `push_denial`. The reason starts `asdlc guard:` and says the branch was not pushed.
- In `src/asdlc/cli.py`, `_guard_hook` looks at the failure before the files, after `_uses_asdlc`. When `git diff` failed it prints `unjudged_denial(undiffed(name, ref, said))` and judges no file of that branch. If `_guard_hook` on `main` loops over several folders of one line (from `push-behind-shell-syntax-seen`), the denial ends the loop, as a `push_denial` does. Every branch the hook judges keeps this refusal.

Tests: `tests/presentation/test_hook.py` for the JSON. In `tests/test_cli.py`, with `guard_hook`, a push on a branch with no merge base with `main` and a push of a branch that changes nothing. The test of a repository without asdlc stays as it is.

## Done when

- The hook denies a push on a branch with no merge base with `main`.
- The reason names the branch and the ref and gives what git printed.
- The hook allows a push of a branch that changes nothing.
- In a repository that does not use asdlc, no push is refused.
- `just check` exits 0.
