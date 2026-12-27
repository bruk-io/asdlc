---
kind: plan
---
# Plan: When asdlc is broken, run-gate refuses any command whose payload merely contains push or merge, such as in a path

## Files that change

- plugins/asdlc/scripts/run-gate
- tests/test_gate.py

## Order of work

### Step 1: Match what the call does, not the whole hook input
- delivers: R1, R2, R3, R4

In `plugins/asdlc/scripts/run-gate`, the call to `asdlc hook run "$1"`, the lines that choose the command through `scripts/command`, and everything from the read of `cwd` down stay as they are. What changes is the `case $input in` after `why=`, which today matches `*merge* | *push* | *git/refs*` against the whole input.

Before that `case`, set the text to be matched. It starts as the whole input. When `$1` is `merge` or `guard`:

- Read `tool_name` and, when it is `Bash`, `tool_input.command` out of the input, in a shell function that runs `awk` under `LC_ALL=C`. Use no `jq` and no Python: a broken install may have neither, and `tests/test_gate.py` runs the script with `PATH=/usr/bin:/bin`.
- The function reads the input as JSON, across all of its lines. It keeps track of strings, their backslash escapes and the depth of `{` and `[`, so that `tool_name` is taken only from the top level and `command` only from the object that is the value of the top-level `tool_input`. A key of either name inside `description`, inside the command itself or in any other object is not taken. A string is read to its closing quote, past any `\"`.
- It returns the command as written in the JSON, with `\/` turned back into `/` so that `git/refs` is still found. It takes the string by its position in the input and does not build it one character at a time.
- It fails when a string or a bracket is not closed, when `tool_name` is not a string, or when the tool is `Bash` and `tool_input.command` is not a string. An empty command is read, not a failure.
- When the tool is `Bash` and the command is read, the text to be matched is the command (R1, R2). When the tool name is read and is not `Bash`, it is the tool name: every tool the MCP matcher in `plugins/asdlc/hooks/hooks.json` names holds `merge` (R3). When the function fails, it stays the whole input (R4).

For any other hook name the text stays the whole input, as today.

The `case` then matches `*merge* | *push* | *git/refs* | *AutoMerge*` against that text, in those letter cases. Change the header comment of the script to say what is matched: the Bash command or the tool's name, and the whole input when they cannot be read.

In `tests/test_gate.py`, add a helper beside `run_gate` that runs the gate on any input it is given, with no installed command, and these tests, under `merge` and under `guard` where the hook takes the call:

- `merge` and `push` in `cwd` (a repository that uses asdlc, at a path holding both words), `transcript_path` and `tool_input.description` let `ls` through.
- `gh pr merge 5`, `git push`, `gh api repos/o/r/git/refs/heads/main` and a `gh api graphql` command naming only `enablePullRequestAutoMerge` are refused.
- A command with an escaped quote before `push`, such as `echo "a" && git push`, is refused, and so is one whose `git/refs` is written `git\/refs` in the JSON.
- `cat .git/MERGE_HEAD` is let through.
- `mcp__github__merge_pull_request`, `mcp__github__enable_pr_auto_merge` and `mcp__github__enable_pull_request_automerge` are refused with a `tool_input` that holds none of the words.
- An input cut off part way, one with no `tool_name`, and a `Bash` call with no `command` are refused when a word is anywhere in them, and let through when none is.

`README.md` already says that a command that mentions a merge or a push is refused, and is not changed.

## Risks

- The reader is the riskiest part. If it returns less than the whole command, a merge or a push goes through with a broken install. If it fails on the input Claude Code sends, the whole input is matched and the fault this work fixes is still there. The tests write their input with `json.dumps`, not with Claude Code.
- The hooks have a 60 second timeout and `"onFailure": "block"`, so a reader that hangs or is very slow on a long command would block calls, the repair ones among them. The time it takes was not measured.
- C1: a command that only mentions a push or a merge, in a path or otherwise, is still refused in a repository that uses asdlc, and so is a repair command that holds one of the words.
- C2: a script, alias or recipe that pushes or merges under another name is still let through with a broken install.
- Other work changes the same script or its tests. `old-install-judges-push` checks a push before asdlc is called, and `gate-github-mcp-writes` adds a `write` hook with its own reading of MCP calls. `push-behind-shell-syntax-seen` makes the guard start for every Bash command, without changing the script. Whichever is built later starts from what is then there and keeps the others' cases.

## Proof

- R1: `tests/test_gate.py`, `ls` with the words in `cwd`, `transcript_path` and `description` is let through, and so is `cat .git/MERGE_HEAD`.
- R2: `tests/test_gate.py`, the merges and pushes written as commands, the auto-merge one and the two escaped ones are refused; `test_a_repository_that_does_not_use_asdlc_is_left_alone` still passes.
- R3: `tests/test_gate.py`, each of the three MCP tool names is refused.
- R4: `tests/test_gate.py`, the three inputs that cannot be read are judged on the whole input.

`just check` exits 0.
