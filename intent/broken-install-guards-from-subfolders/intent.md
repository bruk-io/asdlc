---
kind: intent
author: Bruk Habtu
---
# Intent: A broken install lets a merge or push from a subfolder through

## Problem

When asdlc cannot run, `plugins/asdlc/scripts/run-gate` refuses a merge or a push in a repository that uses asdlc, one with `intent/` on its main. It asks git with `git ls-tree --name-only <ref> -- intent` from the folder the command runs in, and git reads that path relative to the folder. From a subfolder it finds nothing and lets the command through.

This was found on 2026-12-26 by reading the script. It was not tried.

## Proposed outcome

- With a broken install, a merge or push in a repository that uses asdlc is refused from any folder of it.

## Affected users and systems

People whose install of the plugin has failed.

## Constraints

- A repository that does not use asdlc is not refused.
- A command that is neither a merge nor a push is let through, so a broken install can be repaired.

## Open questions

### Q1: Is the same true of a command that changes folder before it pushes?
