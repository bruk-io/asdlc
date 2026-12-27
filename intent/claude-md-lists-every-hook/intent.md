---
kind: intent
author: asdlc-loop
---
# Intent: CLAUDE.md says hooks.json registers three hooks and leaves out the merge gate

## Problem

The Layout section of `CLAUDE.md` says `plugins/asdlc/hooks/hooks.json` registers three hooks: install, lint and guard. The file also registers the merge gate (before Bash and the MCP merge tools, through `scripts/run-gate`), the grant hook, the revoke hook and a restore of the install after a clear.

## Proposed outcome

- What `CLAUDE.md` says about `hooks.json` agrees with every hook the file registers.

## Affected users and systems

People and agents who work in this repository and rely on `CLAUDE.md`. `CLAUDE.md`.

## Constraints

- The hooks behave as they do now.

## Open questions
