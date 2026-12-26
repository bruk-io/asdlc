---
kind: plan
---
# Plan: A broken install lets a merge or push from a subfolder through

## Files that change

- plugins/asdlc/scripts/run-gate
- tests/test_gate.py

## Order of work

### Step 1: Look for intent/ from the top of the repository
- delivers: R1, R2, R3

In `plugins/asdlc/scripts/run-gate`, the loop over `origin/main` and `main` at the end of the script asks `git -C "${cwd:-.}" ls-tree --name-only "$ref" -- intent`. Add `--full-tree` to that call. `ls-tree` then reads the path from the top of the repository, not from the call's folder.

Change nothing else in the script. What is searched for a merge or a push, the `write` hook (`judge_write` and `holds_intent`, which ask GitHub and return before this loop) and the header comment stay as they are, and `README.md` needs no change.

In `tests/test_gate.py`, under both the `merge` and the `guard` hook, using `run_gate`, `run_gate_on` and `bash_call`:

- from a folder made below the top of the `repository` fixture, `git push` and `gh pr merge 5` are refused (exit status 2);
- from the same folder, a call to `mcp__github__merge_pull_request`, `mcp__github__enable_pr_auto_merge` and `mcp__github__enable_pull_request_automerge` is refused;
- in a repository whose `main` holds no `intent/` at its top but does hold one in a folder, such as `sub/intent/`, the same push and merge are let through (exit status 0) from the top and from `sub/`. This needs a repository of its own made with git, because neither the `repository` nor the `remote` fixture has that shape.

The cases already in the file stay as they are. Run `uv run pytest tests/test_gate.py`, then `just check`.

## Risks

- The change is one option on one line. The risk is in what it widens: every subfolder of a repository that uses asdlc now refuses a merge or a push with a broken install. A command run from such a folder that changes to a repository without asdlc before it pushes is refused too, as it is today from the top folder (C1).
- A push into a repository that uses asdlc by `cd` or `git -C` from a folder outside it is still let through (C1). This plan judges the call's folder only, as the spec's design does, and does not follow a change of folder.
- A repository with no `intent/` at its top, judged from a folder that holds its own `intent/`, is refused today and will not be after this. That is what R3 asks.
- `old-install-judges-push` is planned, not built, and changes the same script and its tests. Its plan moves the loop over `origin/main` and `main` into a shell function and keeps the present listing for its fallback. Whichever of the two is built later keeps the other's cases, and its read of `intent/` takes `--full-tree`, in the fallback too.

## Proof

- R1: `tests/test_gate.py`, a push and a merge command from a subfolder of the `repository` fixture exit 2 under `merge` and `guard`.
- R2: `tests/test_gate.py`, each of the three MCP merge and auto-merge tool calls from that subfolder exits 2.
- R3: `tests/test_gate.py`, in a repository with `sub/intent/` and no `intent/` at its top, a push and a merge exit 0 from the top and from `sub/`.

`just check` exits 0.
