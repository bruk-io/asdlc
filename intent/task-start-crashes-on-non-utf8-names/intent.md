---
kind: intent
author: Bruk Habtu
---
# Intent: Starting a task crashes on a file name that is not UTF-8

## Problem

On 2026-12-26 a review found that on macOS `asdlc task start` stops with `UnicodeDecodeError` when main holds a file whose name is not UTF-8. git's message that it cannot create the file holds the name's bytes, and `_git` in `src/asdlc/io/git.py` reads that message strictly. It was reproduced for a name under `api/`, both on main and on pull request #611. `--resume` uses the same code and was not tried.

## Proposed outcome

- `asdlc task start` says what git could not do, and does not crash.

## Affected users and systems

People whose repository holds such a name, on a file system that cannot write it.

## Constraints

- A refused start leaves the checkout as it was.

## Open questions

