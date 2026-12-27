---
kind: spec
---
# Spec: GitHub MCP write tools commit to main without reaching the gate

## Requirements

### R1: Without a grant, a GitHub MCP call to `push_files`, `create_or_update_file` or `delete_file` whose branch is `main`, or that names no branch, is refused in a repository that uses asdlc

The repository is the one the call names, not the one the session is in. It uses asdlc when its `main` holds a file under `intent/`. A subagent has no grant, as `unaccepted-work-on-main.R6` has it.

### R2: The refusal of such a call says why and tells the agent to ask the person

### R3: With a grant, the session's main agent can make such a call

This is while the hook can judge the call. When it fails, R6 holds, grant or not.

### R4: Such a call to a branch other than `main` is not refused

This holds when asdlc is missing or fails too.

### R5: Such a call to a repository that is found to have no `intent/` on its `main` is not refused

What happens when that cannot be found out is C1.

### R6: When the hook that judges such a call fails, a call to `main` is refused unless the repository it names is found to have no `intent/` on its `main`

Failing includes asdlc missing, and an earlier installed command that does not know how to judge the call.

## Design

The three tools get the gate that the merge tools have. The refusal, the grant and the reason it gives are the ones already there.

- `plugins/asdlc/hooks/hooks.json`: one more `PreToolUse` entry, matched on `mcp__.*__(push_files|create_or_update_file|delete_file)`, that runs `run-gate write`, with `"onFailure": "block"`.
- `write` is a new hook name, not more work for `merge`. An earlier installed command reads a write tool as a call it does not judge, and exits 0. It does not know the name `write`, so it fails, and `run-gate` takes over (R6).
- `src/asdlc/io/hook.py`: reads the call's `owner`, `repo` and `branch`, with the session and agent ids. A call with no `owner` or `repo` names no GitHub repository and is not judged. GitHub's own server (`github/github-mcp-server`, read at commit abadc77) requires `owner`, `repo` and `branch` for all three tools.
- `src/asdlc/io/github.py`: asks through `gh` whether the named repository can be read and whether its `main` holds `intent/`. It hands back yes, no or unknown. A "not found" for `intent/` is a no only when the repository's `main` can be read.
- `src/asdlc/domain/merge.py`: a write to `main` is the act "would move main", so `refusal` judges it as it judges a push (R1, R3). `main` and `refs/heads/main` both count. Any other named branch does not (R4).
- `src/asdlc/cli.py`: gains `hook run write`. It asks about the repository only for a write to `main` with no grant. A yes or an unknown refuses, and a no does not (R5).
- `src/asdlc/presentation/hook.py`: words the refusal through `merge_denial` (R2). An unknown also says that asdlc could not find out whether the repository uses it.
- `plugins/asdlc/scripts/run-gate`: today its fallback looks for `merge`, `push` or `git/refs` in the input, so a failed hook would let `create_or_update_file` and `delete_file` through. For `write` it reads the call's `owner`, `repo` and `branch` instead, from the fields of `tool_input` and never from text inside another value, such as a file's content. A field it cannot read with certainty is taken as not known, and a branch not known is taken as `main`. A branch that is named and is not `main` is let through (R4). Otherwise it asks `gh` the same question as above, and exits 2 unless the answer is no (R6).
- `tests/test_gate.py`, `tests/domain`, `tests/io`: the matcher catches the three tools, and each requirement is checked, with the `gh` stand-in for the question about the repository.
- `README.md`: adds these calls to the list of what is refused without a grant. `CLAUDE.md`: names the new hook, as `claude-md-lists-every-hook.R1` requires.

The intents `old-install-judges-push` and `broken-install-refuses-only-pushes` also change `run-gate`. Whichever is built later has to keep the others' cases.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A GitHub MCP write to a branch other than `main` is not refused. | R4 |
| In a repository with no `intent/` on its `main`, nothing is refused. | R5, when it can be found out. Not met when it cannot: see C1 |
| With a grant, the session's main agent can still do what it can do today. | R3 |
| When the hook that judges a call fails, the call is not let through to `main`. | R6 |

## Open questions from intent

### Q1: Does concern C1 of the `unaccepted-work-on-main` spec, which accepts that "a direct API call" is not stopped, cover these tools? The audit judged that it does not clearly, because C1 is about an agent with a shell and the design does gate the GitHub MCP surface.
- answer: carried

This is a reading of an accepted document, for its owner. Carried to C2, where it is decided.

### Q2: Is a call that names no branch to be treated as a call to `main`?
- answer: carried

GitHub's own server requires `branch` for the three tools, so the case arises only with another server or a call that server would reject. Carried to C3, where it is decided.

### Q3: Requiring a pull request on `main` in the repository's settings, as the README advises, would block these writes. Is that enough where it is set?
- answer: carried

Carried to C4, where it is decided.

## Areas of concern

### C1: When the repository cannot be looked up, two constraints cannot both hold
- owner: Bruk Habtu

"In a repository with no `intent/` on its `main`, nothing is refused" and "When the hook that judges a call fails, the call is not let through to `main`" conflict when `gh` cannot say whether the named repository has `intent/`: it is missing, signed out, offline, or sees less than the MCP server's token does. Refusing may refuse a write to a repository that does not use asdlc. Allowing may let a write through to the `main` of one that does.

**Decided 2026-12-25 by an agent in the owner's place:** refuse, and say in the reason that the repository could not be looked up (R6). With a grant and a working hook, the main agent can still make the call.

Reason: letting it through would let an unjudged write reach the `main` of a repository that uses asdlc. The refusal covers only writes to `main`, and a person can allow one.

Not taken: allowing the call when the repository cannot be looked up.

### C2: Whether the accepted concern about direct API calls covers these tools
- owner: Bruk Habtu

If C1 of the `unaccepted-work-on-main` spec covers them, leaving them open was accepted and this work narrows that concern. If it does not, this work closes a gap in what was built.

**Decided 2026-12-25 by an agent in the owner's place:** treat it as a gap, and build this work.

Reason: the spec of `unaccepted-work-on-main` gates the GitHub MCP merge tools, and these tools move `main` as well.

Not taken: reading its accepted concern as covering these tools, and closing the intent.

### C3: A call that names no branch
- owner: Bruk Habtu

With no branch, a server might commit to the repository's default branch, which is often `main`.

**Decided 2026-12-25 by an agent in the owner's place:** treat a missing or empty branch as `main` (R1).

Reason: such a call may commit to the default branch, which is often `main`.

Not taken: letting a call with no branch through.

### C4: Whether requiring a pull request on `main` is enough
- owner: Bruk Habtu

Where the repository requires a pull request, GitHub would block these writes without the hook. The hook cannot count on the setting: the intent asks for a refusal in any repository that uses asdlc, and the refusal is what tells the agent to ask the person.

**Decided 2026-12-25 by an agent in the owner's place:** build the hook whether or not the setting is on.

Reason: the hook cannot count on the setting, and its refusal is what tells the agent to ask the person.

Not taken: relying on the repository's settings where a pull request is required on `main`.

### C5: Another GitHub MCP tool could still commit to `main`
- owner: Bruk Habtu

The outcome covers any GitHub MCP call that would commit to `main`. The problem names three tools, and the merge tools are gated already. `update_pull_request_branch` commits to a pull request's own branch, which is `main` when the pull request is from `main`, and its arguments do not name that branch.

**Decided 2026-12-25 by an agent in the owner's place:** leave `update_pull_request_branch` out, and say so in `README.md`.

Reason: it commits to `main` only for a pull request whose own branch is `main`, and its arguments do not say which branch that is.

Not taken: refusing it without a grant, which would refuse the ordinary update of a pull request's branch.
