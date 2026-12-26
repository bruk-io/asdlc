---
kind: intent
author: Bruk Habtu
---
# Intent: A document command goes on when git left a file out

## Problem

On 2026-12-26 a builder found that `asdlc plan new` and the other commands that make a document go on when `git switch` could not create a file whose name is not UTF-8 and still exited 0. The file shows as deleted in the checkout, so a later `git add -A` would commit the deletion. Before pull request #635 they crashed and put the checkout back.

## Proposed outcome

- A command that makes a document refuses when git could not create a file, and leaves the checkout as it was.

## Affected users and systems

People whose repository holds such a name, on a file system that cannot write it.

## Constraints

- A switch that leaves nothing out refuses nothing.

## Open questions

