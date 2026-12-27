---
kind: plan
---
# Plan: GitHub MCP write tools commit to main without reaching the gate

## Files that change

- src/asdlc/io/hook.py
- src/asdlc/io/github.py
- src/asdlc/domain/merge.py
- src/asdlc/presentation/hook.py
- src/asdlc/cli.py
- plugins/asdlc/scripts/run-gate
- plugins/asdlc/hooks/hooks.json
- tests/io/test_hook.py
- tests/io/test_github.py
- tests/domain/test_merge.py
- tests/presentation/test_hook.py
- tests/conftest.py
- tests/test_cli.py
- tests/test_gate.py
- README.md
- CLAUDE.md

## Order of work

The hook is registered last, so that no call reaches it before the command and the fallback in `run-gate` both know it. `just check` runs every test.

### Step 1: Read a write call and decide whether it writes to main

Groundwork for step 3.

In `src/asdlc/io/hook.py`, add a frozen dataclass for a write to a GitHub repository (`owner`, `repo`, `branch`, `cwd`, `session`, `agent`) and a reader for it, beside `read_gated_call`. The reader takes a tool whose name matches `mcp__.*__(push_files|create_or_update_file|delete_file)` and gives the fields of `tool_input`. It gives nothing for any other call, and for one with no `owner` or no `repo`. A `branch` that is missing, empty or not a string is read as empty.

In `src/asdlc/domain/merge.py`, add a function that says whether a named branch is `main`: true for empty, `main` and `refs/heads/main`, false for any other. Such a write is `Act.PUSH`, so `refusal` judges it as it is.

Tests: `tests/io/test_hook.py` for each tool, another tool, a call with no `owner` or `repo` and one with no `branch`. `tests/domain/test_merge.py` for each branch name.

### Step 2: Ask GitHub whether the named repository uses asdlc

Groundwork for steps 3 and 4.

In `src/asdlc/io/github.py`, add a function that takes a folder, an owner and a repository name and gives yes, no or unknown. It runs the program `program` names, through `_run`, with GET requests only:

1. `api repos/<owner>/<repo>/contents/intent?ref=main`. A JSON array that holds at least one entry is yes. An object, which is a file named `intent`, is no.
2. When that ends with `HTTP 404` in its error, `api repos/<owner>/<repo>/branches/main`. When this succeeds the answer is no, and otherwise unknown.
3. Any other failure, an answer that cannot be read, and a program that cannot be run are unknown.

An owner or repository name that holds anything but letters, digits, `-`, `_` and `.`, or that is `.` or `..`, is unknown and nothing is run.

The stand-in `GH_STAND_IN` in `tests/conftest.py` answers only the calls asdlc makes today. Teach it these two, from files beside it, including a 404 and a failure. Tests in `tests/io/test_github.py`: yes, a file named `intent`, no, a repository whose `main` cannot be read, another failure, and no program.

### Step 3: Add `asdlc hook run write`
- delivers: R2, R3, R5

In `src/asdlc/cli.py`, add `_write_hook` and `"write"` in `_HOOKS`, and name it in the docstring of `hook_run`. It reads the call with step 1's reader. It stops with no output when there is no call or the branch is not `main`. It then reads the grant with `grants.held` and asks `refusal((Act.PUSH,), granted, call.agent)`. When nothing is refused it stops, so a granted main agent starts no `gh`. Otherwise it asks step 2's question, from the call's `cwd`. A no lets the call through. A yes and an unknown print the denial. The session's own repository plays no part.

In `src/asdlc/presentation/hook.py`, `merge_denial` takes a flag for an unknown answer, and then also says that asdlc could not find out whether the repository uses it. Without the flag its text does not change.

Tests: `tests/presentation/test_hook.py` for both wordings. `tests/test_cli.py`, with the `gh` stand-in: a yes refused with the reason and what to ask the person, an unknown refused and saying so, a no let through, a granted main agent let through with no `gh` call, and a subagent refused in a granted session.

### Step 4: Refuse in `run-gate` when the hook cannot judge a write
- delivers: R6

In `plugins/asdlc/scripts/run-gate`, when `$1` is `write` and the command is missing or fails, take its own path before the `case` on `merge`, `push` and `git/refs`. The `merge` and `guard` paths do not change.

- Read `owner`, `repo` and `branch` from the direct members of `tool_input`, with `awk`, which follows strings and nesting. A key or text inside another value, such as a file's content, is never read as one of the three. A value that holds a backslash, is not a string, or appears twice is not known.
- A branch that is known, and is not empty, `main` or `refs/heads/main`, is let through with the `systemMessage` that the call was not checked.
- Otherwise ask step 2's question in `sh`, with the program `git -C <cwd> config --get asdlc.gh` names and `gh` when it names none, and with the same check of the two names. An owner or repository that is not known is unknown.
- A no exits 0. A yes or an unknown exits 2, with a reason on stderr that says the hook could not run, says when the repository could not be looked up, and tells the agent to ask the person.

A grant is not read on this path. An installed command from before step 3 has no hook `write` and exits with a failure, so it takes this path too.

Tests in `tests/test_gate.py`, with the command missing and with it failing: each of the three tools refused for `main` and for no branch; another branch let through; a repository with no `intent/` let through; an unknown refused; and a `content` that holds `"branch": "other"` or an `owner` of its own, which changes nothing.

### Step 5: Register the hook and say what is refused
- delivers: R1, R4

In `plugins/asdlc/hooks/hooks.json`, add a `PreToolUse` entry matched on `mcp__.*__(push_files|create_or_update_file|delete_file)` that runs `run-gate write`, with `"timeout": 60` and `"onFailure": "block"`, and name these calls in the file's `description`.

In `README.md`, add `write` to the hook names in the row for `asdlc hook run`. Under "Who may merge", add these three calls to `main`, or with no branch, to what is refused, both with a grant missing and when the hook cannot run. Say that `update_pull_request_branch` is not refused. In `CLAUDE.md`, name `asdlc hook run write` and when it runs, in the `plugins/asdlc/` entry of the Layout section.

Tests in `tests/test_gate.py`: the matcher in `hooks.json` matches the three tools and not a tool that reads; the installed command and `run-gate write` together refuse a write to `main` and let another branch through.

## Risks

- Step 4 is the riskiest: it reads JSON in `sh` and `awk`. A mistake either lets a write reach `main` when asdlc is broken, or refuses writes to other branches.
- `content` can be a whole file. An `awk` that takes the input a character at a time may be slow enough on a large one to pass the hook's 60 seconds, and a timeout blocks the call whatever its branch. Test step 4 with a large `content`.
- With a broken install, a tool of another MCP server that has one of these names and no `owner` or `repo` is refused, because step 4 cannot tell which repository it writes to. The working hook does not judge it.
- A `gh` that is missing, signed out, offline or sees less than the MCP server's token does makes a write to `main` refused in a repository that does not use asdlc (C1). A grant and a working hook still let the main agent through.
- A server that names these tools differently, or a further tool that commits to `main`, is not judged. `update_pull_request_branch` is left out on purpose (C5).
- The intents `old-install-judges-push` and `broken-install-refuses-only-pushes` also change `run-gate`. Whichever is built later has to keep the others' cases.
- The work does not depend on branch protection (C4), and treats these tools as a gap in `unaccepted-work-on-main` (C2). A call with no branch is judged as `main` (C3).

## Proof

- R1: `tests/test_cli.py`, a yes is refused for `main` and for no branch, and a subagent is refused in a granted session. `tests/test_gate.py`, the matcher matches the three tools and `run-gate write` passes the refusal on.
- R2: `tests/presentation/test_hook.py` and `tests/test_cli.py`, the reason says the call would move `main` and to ask the person.
- R3: `tests/test_cli.py`, after `hook run grant` the main agent's write to `main` prints nothing.
- R4: `tests/test_cli.py`, another branch prints nothing. `tests/test_gate.py`, another branch exits 0 with the command missing and with it failing.
- R5: `tests/test_cli.py`, a repository with no `intent/` on its `main` prints nothing. `tests/io/test_github.py`, the answer is no only when `main` can be read.
- R6: `tests/test_gate.py`, step 4's cases with the command missing, failing and lacking the hook `write`.
