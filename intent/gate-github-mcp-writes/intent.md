---
kind: intent
author: asdlc-loop
---
# Intent: GitHub MCP write tools commit to main without reaching the gate

## Problem

With no grant, an agent in a repository that uses asdlc cannot merge a pull request or push to `main` with `git push`. The GitHub MCP tools `push_files`, `create_or_update_file` and `delete_file` can commit straight to `main`, and nothing judges those calls.

What was reproduced: the hook's reader returned nothing for `mcp__github__push_files`, `mcp__github__create_or_update_file` and `mcp__github__delete_file` with the branch `main`. Of the GitHub MCP calls, only those that merge were judged. The matcher in `plugins/asdlc/hooks/hooks.json` agrees, so no hook runs for the three tools. The reproduction was run at commit 202700b. It was not run against a real GitHub server.

The accepted intent `unaccepted-work-on-main` says an agent with no instruction to act for the requester cannot put work on `main` by pushing. `push_files` is an ordinary way to do that by accident, not a way of getting round the hooks.

## Proposed outcome

- With no grant, a GitHub MCP call that would commit to `main` in a repository that uses asdlc is refused.
- A refusal says why and tells the agent to ask the person.

## Affected users and systems

The requester, who accepts work by merging it. Agents that have the GitHub MCP tools, in a repository that uses asdlc. The plugin's hooks.

## Constraints

- A GitHub MCP write to a branch other than `main` is not refused.
- In a repository with no `intent/` on its `main`, nothing is refused.
- With a grant, the session's main agent can still do what it can do today.
- When the hook that judges a call fails, the call is not let through to `main`.

## Open questions

### Q1: Does concern C1 of the `unaccepted-work-on-main` spec, which accepts that "a direct API call" is not stopped, cover these tools? The audit judged that it does not clearly, because C1 is about an agent with a shell and the design does gate the GitHub MCP surface.

### Q2: Is a call that names no branch to be treated as a call to `main`?

### Q3: Requiring a pull request on `main` in the repository's settings, as the README advises, would block these writes. Is that enough where it is set?
