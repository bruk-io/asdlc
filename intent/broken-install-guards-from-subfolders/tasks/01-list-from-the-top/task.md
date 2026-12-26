---
kind: task
step: 1
delivers: [R1, R2, R3]
size: 2
---
# Task: Look for intent/ from the top of the repository when asdlc cannot run

## What to build

This is step 1, the only step, of `intent/broken-install-guards-from-subfolders/plan.md`.

When asdlc is missing or fails, `plugins/asdlc/scripts/run-gate` refuses a merge or a push in a repository that uses asdlc, one with `intent/` on its `main`. The loop over `origin/main` and `main` at the end of the script asks `git -C "${cwd:-.}" ls-tree --name-only "$ref" -- intent`. `ls-tree` reads that path from the folder it runs in, so from a subfolder it lists nothing and the command is let through. Add `--full-tree` to that call, so the path is read from the top of the repository.

Change nothing else in the script: not what is searched for a merge or a push, not the `write` hook (`judge_write` and `holds_intent`), not the header comment. `README.md` needs no change.

In `tests/test_gate.py`, under both the `merge` and the `guard` hook, using `run_gate`, `run_gate_on` and `bash_call`:

- from a folder made below the top of the `repository` fixture, `git push` and `gh pr merge 5` are refused (exit status 2);
- from the same folder, a call to `mcp__github__merge_pull_request`, `mcp__github__enable_pr_auto_merge` and `mcp__github__enable_pull_request_automerge` is refused;
- in a repository whose `main` holds no `intent/` at its top but does hold one in a folder, such as `sub/intent/`, the same push and merge are let through (exit status 0) from the top and from `sub/`. Neither the `repository` nor the `remote` fixture has that shape, so this case makes its own repository with git.

The cases already in the file stay as they are.

Only the folder the call runs in is judged. A `cd` or `git -C` in the command is not followed (area of concern C1 in the spec, owner Bruk Habtu), and this task does not change that.

`old-install-judges-push` changes the same script and tests. If its work is on `main` when this is built, keep its cases, and give every read of `intent/` on `main` in `run-gate` `--full-tree`, its fallback included.

## Done when

- With asdlc missing or failing, under `merge` and `guard`, `git push` and `gh pr merge 5` from a subfolder of a repository that uses asdlc exit 2 (R1).
- From that subfolder, each of the three MCP merge and auto-merge tool calls above exits 2 under `merge` and `guard` (R2).
- In a repository whose `main` holds `sub/intent/` and no `intent/` at its top, a push and a merge exit 0 from the top and from `sub/` (R3).
- `tests/test_gate.py` holds a case for each of the three lines above, and the cases that were there before are unchanged.
- `just check` exits 0.
