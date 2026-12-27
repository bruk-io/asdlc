---
kind: intent
author: Bruk Habtu
---
# Intent: Copying a repository for a replayed task survives git's own maintenance

## Problem

On 2026-12-25, under a load average of 80 to 125, an `asdlc eval start` test failed because a copy of the repository met a `.git/objects/maintenance.lock` that vanished while it was being copied. An agent reported this once; it has not been reproduced. `src/asdlc/io/evals.py` copies `.git` folders with `shutil.copytree`, which fails when a file it listed is gone.

## Proposed outcome

- A replayed task starts while git's background maintenance is running in the repository being copied.

## Affected users and systems

Anyone running `asdlc eval start`, and anyone running `just check`.

## Constraints

- A file that belongs to the repository's history is never left out of the copy without an error.

## Open questions

### Q1: Is this what makes the other `eval start` tests fail under load?
