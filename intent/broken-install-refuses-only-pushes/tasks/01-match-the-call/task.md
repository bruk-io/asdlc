---
kind: task
step: 1
delivers: [R1, R2, R3, R4]
size: 5
---
# Task: With a broken install, run-gate matches the command or the tool's name, not the whole hook input

## What to build

The plan's step 1, the whole of it: `intent/broken-install-refuses-only-pushes/plan.md`. It changes `plugins/asdlc/scripts/run-gate` and `tests/test_gate.py`, and nothing else. It is a 5 because the script has to read JSON with `awk` alone, and a reader that returns too little lets a merge or a push through.

Today `run-gate` matches `*merge* | *push* | *git/refs*` against the whole of the hook's input, `cwd` and `transcript_path` included. The call to `asdlc hook run "$1"`, the choice of command through `scripts/command`, and everything from the read of `cwd` down stay as they are. What changes is the `case $input in` after `why=`.

Before that `case`, set the text to be matched. It starts as the whole input. When `$1` is `merge` or `guard`:

- Read `tool_name` and, when it is `Bash`, `tool_input.command` out of the input, in a shell function that runs `awk` under `LC_ALL=C`. Use no `jq` and no Python: a broken install may have neither, and `tests/test_gate.py` runs the script with `PATH=/usr/bin:/bin`.
- The function reads the input as JSON, across all of its lines. It keeps track of strings, their backslash escapes and the depth of `{` and `[`, so that `tool_name` is taken only from the top level and `command` only from the object that is the value of the top-level `tool_input`. A key of either name inside `description`, inside the command itself or in any other object is not taken. A string is read to its closing quote, past any `\"`.
- It returns the command as written in the JSON, with `\/` turned back into `/` so that `git/refs` is still found. It takes the string by its position in the input and does not build it one character at a time.
- It fails when a string or a bracket is not closed, when `tool_name` is not a string, or when the tool is `Bash` and `tool_input.command` is not a string. An empty command is read, not a failure.
- When the tool is `Bash` and the command is read, match the command. When the tool name is read and is not `Bash`, match the tool name: every tool the MCP merge matcher in `plugins/asdlc/hooks/hooks.json` names holds `merge`. When the function fails, match the whole input.

For any other hook name the text stays the whole input.

The `case` then matches `*merge* | *push* | *git/refs* | *AutoMerge*` against that text, in those letter cases. Change the script's header comment to say what is matched: the Bash command or the tool's name, and the whole input when they cannot be read. `README.md` already says that a command that mentions a merge or a push is refused, and is not changed.

In `tests/test_gate.py`, add a helper beside `run_gate` that runs the gate on any input it is given, with no installed command, and the tests under "Done when", under `merge` and under `guard` where the hook takes the call.

The spec's areas of concern C1 and C2 stay as the spec records them: a command that only mentions a push or a merge is still refused, and a script or alias that pushes or merges under another name is still let through. This task changes neither.

The hook has a 60 second timeout and `"onFailure": "block"`, so a reader that hangs or is very slow on a long command would block calls, the repair ones among them. Other intents (`old-install-judges-push`, `gate-github-mcp-writes`) change the same script or its tests: start from what is then on `main` and keep their cases.

## Done when

With no installed command, in a repository that uses asdlc, the tests show each of these:

- `ls` is let through with `merge` and `push` in `cwd` (the repository at a path holding both words), in `transcript_path` and in `tool_input.description`.
- `gh pr merge 5`, `git push`, `gh api repos/o/r/git/refs/heads/main` and a `gh api graphql` command naming only `enablePullRequestAutoMerge` are refused.
- A command with an escaped quote before `push`, such as `echo "a" && git push`, is refused, and so is one whose `git/refs` is written `git\/refs` in the JSON.
- `cat .git/MERGE_HEAD` is let through.
- `mcp__github__merge_pull_request`, `mcp__github__enable_pr_auto_merge` and `mcp__github__enable_pull_request_automerge` are refused with a `tool_input` that holds none of the words.
- An input cut off part way, one with no `tool_name`, and a `Bash` call with no `command` are refused when a word is anywhere in them, and let through when none is.

And:

- The script's header comment says what is matched.
- The script calls neither `jq` nor Python.
- `just check` exits 0.
