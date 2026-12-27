---
kind: intent
author: Bruk Habtu
---
# Intent: Branch new goes on when git left a file out

## Problem

On 2026-12-26, while pull request #649 was built, it was found that `asdlc branch new` goes on when git could not create a file and still exited 0, so the file shows as deleted in the checkout. With a name that is not UTF-8 it ends in a traceback instead. The document commands now refuse in both cases.

## Proposed outcome

- `branch new` refuses when git could not create a file, and leaves the checkout as it was.

## Affected users and systems

People whose repository holds a file their file system cannot write.

## Constraints

- A switch that leaves nothing out refuses nothing.

## Open questions

