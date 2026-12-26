---
kind: intent
author: Bruk Habtu
---
# Intent: A broken install lets a push through from a folder with a quote in its name

## Problem

When asdlc cannot run, `plugins/asdlc/scripts/run-gate` reads the folder of a merge or a push out of the hook's input with `sed`. A folder whose path holds a quote or a backslash comes out cut short or still escaped, `git -C` fails, and the command is let through. A review on 2026-12-26 reproduced this from a subfolder.

## Proposed outcome

- With a broken install, a merge or push is refused whatever the folder's name holds.

## Affected users and systems

People whose install of the plugin has failed and whose repository has such a path.

## Constraints

- A repository that does not use asdlc is not refused.

## Open questions

