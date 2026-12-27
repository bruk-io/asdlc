---
kind: intent
author: asdlc-loop
---
# Intent: A venv whose Python has gone is not rebuilt, and install reports success

## Problem

When the Python inside an installed plugin's environment has gone, `scripts/install` does not rebuild the environment, and reports success. After a good install, `venv/bin/python` was pointed at a missing file. The next run exited 0 and rebuilt nothing, and both `venv/bin/asdlc` and the session's copy failed with status 126, "cannot execute".

The impact is low: the link goes through uv's folder for the minor version, so it breaks only if that Python install is removed, and the next merge to `main` changes the stamp and rebuilds it.

## Proposed outcome

- When the environment's Python is missing, the next run of `scripts/install` leaves a working `asdlc`, or says why it could not and exits 1.

## Affected users and systems

People who use the installed plugin. Its lint and guard hooks call the installed command.

## Constraints

- A working install of the wanted version is not rebuilt at each session start.

## Open questions
