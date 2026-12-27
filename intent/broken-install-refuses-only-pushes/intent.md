---
kind: intent
author: asdlc-loop
---
# Intent: When asdlc is broken, run-gate refuses any command whose payload merely contains push or merge, such as in a path

## Problem

When `asdlc` is missing or fails, `plugins/asdlc/scripts/run-gate` looks for `merge`, `push` or `git/refs` anywhere in the hook's input, including `cwd` and `transcript_path`, not only in the command. In a repository that uses asdlc, a path that holds one of those words makes it refuse commands that are neither a merge nor a push. Running the script with no installed command, an `ls` with `"transcript_path":"/x/merge-notes/t.jsonl"` exited 2; without that field it was let through.

The script's header says every other command is let through, and `README.md` says a command that mentions a merge or a push is refused.

## Proposed outcome

- With a broken install, a command that is neither a merge nor a push is let through, whatever the paths in the hook's input contain.

## Affected users and systems

People who use the asdlc plugin in a repository that uses asdlc, when its install is broken. `plugins/asdlc/scripts/run-gate`.

## Constraints

- With a broken install, a merge or a push is still refused in a repository that uses asdlc, including a merge through a GitHub MCP tool.
- A broken install can still be repaired from the session.

## Open questions
