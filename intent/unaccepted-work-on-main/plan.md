---
kind: plan
---
# Plan: Nothing reaches main unless a person accepted it

## Files that change

- plugins/asdlc/hooks/hooks.json
- plugins/asdlc/scripts/run-gate (new)
- plugins/asdlc/skills/allow-merge/SKILL.md (new)
- plugins/asdlc/.claude-plugin/plugin.json
- src/asdlc/domain/merge.py (new)
- src/asdlc/domain/shell.py
- src/asdlc/io/git.py
- src/asdlc/io/grants.py (new)
- src/asdlc/io/hook.py
- src/asdlc/presentation/hook.py
- src/asdlc/cli.py
- tests/domain/test_merge.py (new)
- tests/domain/test_shell.py
- tests/io/test_git.py
- tests/io/test_grants.py (new)
- tests/io/test_hook.py
- tests/presentation/test_hook.py (new)
- tests/test_cli.py
- tests/test_evals.py
- tests/test_gate.py (new)
- pyproject.toml
- uv.lock
- README.md

## Order of work

### Step 1: Try what Claude Code does not document, and read the new hook fields

Groundwork for steps 3, 4 and 6. With a throwaway plugin outside the repository, whose hooks append their input to a file, record:

- what a `PreToolUse` input carries for the main agent, a subagent and a Workflow agent, and whether the hook fires in each
- what a `UserPromptExpansion` input carries when a person types a plugin command, and what `command_name` reads
- whether a scheduled or `/loop` prompt that holds the command fires `UserPromptExpansion`
- whether `asdlc` is still on `PATH` after `/clear` and after compaction with the `SessionStart` matcher `startup|resume|fork`

`src/asdlc/io/hook.py` gains readers for the session id, the agent id and the command name, tested in `tests/io/test_hook.py` on the recorded inputs. The findings are written into those tests' docstrings.

Stop and go back to the requester if a scheduled prompt counts as typed (R4), if a subagent cannot be told from the main agent (R6), or if a hook does not fire in a Workflow agent (R1).

### Step 2: Decide what a command does to main

Groundwork for step 4. `src/asdlc/domain/shell.py` already splits a command line into parts and finds `git push`; it gains the words of each part, following `cd` and `git -C` to the folder each runs in. `src/asdlc/domain/merge.py` takes those words and plain facts (the current branch, where a bare push would go) and says whether a part merges a pull request (`gh pr merge`, a `gh api` merge route, a GraphQL `mergePullRequest`) or would move `main` (a refspec to `main`, a bare push that goes to `main`, `--all`, `--mirror`). `src/asdlc/io/git.py` gains the destination of a bare push. All of it is unit tests on plain strings, but the git call.

### Step 3: The grant
- delivers: R3, R4, R7, R8

`plugins/asdlc/skills/allow-merge/SKILL.md` with `disable-model-invocation: true`. `src/asdlc/io/grants.py` writes, reads and removes `grants/<session id>` under `CLAUDE_PLUGIN_DATA`, and refuses a session id that is not letters, digits, `-` and `_`. `src/asdlc/cli.py` gains `hook run grant` and `hook run revoke`. `hooks.json` registers them on `UserPromptExpansion` and `SessionEnd`, and `revoke` on a resumed `SessionStart` too, because a killed session never ended. `tests/test_evals.py` passes over a skill that the model cannot load, as agreed under C6, with a test that a skill the model can load is still held to both cases.

### Step 4: Refuse a merge or a push to main
- delivers: R1, R2, R5, R6, R9, R10, R12

It comes after step 3, so there is never a `main` that refuses merges with no way to grant one. `cli.py` gains `hook run merge`: it reads the call, asks `domain/merge.py`, and prints a denial worded in `src/asdlc/presentation/hook.py`. A call with an agent id has no grant. A repository whose `main` has no `intent/` is left alone. `plugins/asdlc/scripts/run-gate` (new) runs the hook: when `asdlc` is missing or fails, it exits 2 in a repository that uses asdlc and 0 elsewhere. `hooks.json` registers it on `Bash` and `mcp__.*__merge_pull_request`, with `"onFailure": "block"` and no `if`. `README.md` describes the command, what is refused, and the minimum Claude Code version, 2.1.295.

### Step 5: A push is not let through because the install failed
- delivers: R11

The guard's two entries in `hooks.json` go through `run-gate` too, with `"onFailure": "block"`. Tested in `tests/test_gate.py` with no `asdlc` installed.

### Step 6: The install, and the release
- delivers: R13, R14

`SessionStart` in `hooks.json` gets the matcher `startup|resume|fork`. If step 1 found that `PATH` is lost after `/clear`, add a second `SessionStart` entry for `clear` that only restores the `PATH` line. The version in `plugin.json`, `pyproject.toml`, `uv.lock` and the version test in `tests/test_cli.py` moves on, because an installed plugin takes new hooks only when it does.

## What step 1 found

On 2026-12-24, on Claude Code 2.1.358. The records are in `tests/io/test_hook.py`. Nothing sends the plan back, and three steps gain something:

- Step 3: a scheduled prompt fires no expansion, but the model can then load the command's text. The skill's text claims no grant.
- Step 4: `claude -p` with the command as its prompt counts as typed, so the merge gate refuses a command line that runs `claude` with the grant command in it.
- Step 6: `PATH` is lost after `/clear` under the new matcher. It survives compaction. A second `SessionStart` entry for `clear` copies the installed command for the new session, installing nothing, and puts it on `PATH`.

## Risks

- Step 1 is the riskiest: the design rests on it, and it can send the spec back (C7, C1).
- From the moment step 4 is merged and installed, an agent in this repository cannot merge until the command is typed, including the one building the next task.
- C1: a script, an alias, `bash -c`, or writing the grant file gets round the hooks. Accepted.
- The merge hook runs on every `Bash` call, so it adds the time `asdlc` takes to start to each.
- With `onFailure` set to `block`, a hook that times out blocks the call.
- A Claude Code older than 2.1.295 ignores `onFailure`, so there the hooks fail open.
- `gh pr merge -R <another repository>` is judged by the repository the command runs in.
- C6: step 3 narrows a check. Its new test has to show that nothing else is let off.

## Proof

- R1: `tests/domain/test_merge.py` for each way of merging; `tests/test_cli.py` for the denial; by hand, `gh pr merge` on a real pull request in a session with no grant is refused.
- R2: `tests/domain/test_merge.py` for each way a push moves `main`, and `tests/io/test_git.py` for where a bare push goes.
- R3: by hand, typing `/asdlc:allow-merge` leaves a grant file for the session.
- R4: step 1's records, and by hand: asking Claude to run the command, and a prompt that mentions it, leave no grant.
- R5: `tests/test_cli.py`, with a grant in place, and by hand the merge from R1 then works.
- R6: `tests/test_cli.py`, a call with an agent id and a grant is refused.
- R7: `tests/test_cli.py`, a grant for another session id does nothing.
- R8: `tests/io/test_grants.py` and `tests/test_cli.py`, `hook run revoke` removes it; by hand, after the session ends the file is gone.
- R9: `tests/presentation/test_hook.py`, the reason and the command to ask for.
- R10: `tests/test_gate.py`, a failing `asdlc` exits 2.
- R11: `tests/test_gate.py`, a missing `asdlc` exits 2 in a repository with `intent/`.
- R12: `tests/test_gate.py` and `tests/test_cli.py`, the same calls in a repository without `intent/` are let through.
- R13: `tests/test_gate.py` reads the matcher from `hooks.json`.
- R14: by hand, `asdlc --version` after `/clear` and after compaction.
- All of it: `just check`, and `claude plugin validate plugins/asdlc`.
