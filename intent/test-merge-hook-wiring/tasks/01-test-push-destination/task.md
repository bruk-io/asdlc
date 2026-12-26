---
kind: task
step: 1
delivers: [R1]
size: 2
---
# Task: Test that the merge hook reads a folder's push destination

## What to build

Step 1 of the plan. A test, and no source change: nothing covers that `_where` in `src/asdlc/cli.py` hands the merge hook each folder's push destination, which `push_destination` in `src/asdlc/io/git.py` reads.

In `tests/test_cli.py`, beside `test_a_merge_is_refused_until_the_session_has_a_grant`, add a test that uses the `remote` and `tmp_path_factory` fixtures and `monkeypatch`. Set `CLAUDE_PLUGIN_DATA` to a new temporary folder, so there is no grant. In the clone, run `git config push.default upstream` and `git switch -c work --track origin/main` with the `git` helper the file already imports. Give the file's `_merge_hook` helper `_bash("git push", remote)` and expect `deny` in what it returns. The branch is not named `main`, so only the push destination can make the hook refuse.

Then, by hand, make `_where` hand `Checkout` an empty string in place of `git.push_destination(root)`, see the new test fail, and put the code back.

If the new test fails on unchanged code, stop there and take it back to the intent's author, as C1 in the spec records. Do not change what the hook refuses to make the test pass.

## Done when

- A test in `tests/test_cli.py` gives the merge hook a bare `git push`, with no grant, on a branch not named `main` that tracks `origin/main` with `push.default=upstream`, and expects a refusal.
- The new test fails when `_where` hands an empty push destination, and passes with the code put back.
- No file under `src/` is changed and no existing test is changed.
- `just check` exits zero.
