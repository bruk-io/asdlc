---
kind: intent
author: Bruk Habtu
---
# Intent: A hook never ends on an input that is one control byte

## Problem

On 2026-12-26 an agent working on pull request #643 found that the awk programs in `called()` and `written()` in `plugins/asdlc/scripts/run-gate` never end when the hook's input is the single byte 0x01, which is their record separator. Claude Code sends JSON, so this is not an input it is known to send.

## Proposed outcome

- The hook answers on any input.

## Affected users and systems

The plugin's hooks.

## Constraints

- A call that is refused today is still refused.

## Open questions

