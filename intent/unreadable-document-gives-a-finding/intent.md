---
kind: intent
author: asdlc-loop
---
# Intent: An unreadable .md under intent/ ends in a Python traceback

## Problem

`asdlc document check` ends in a Python traceback when a `.md` entry under `intent/` cannot be read. It exits 1, which is the status for findings. Three cases do this:

- a dangling symlink, `intent/zz/.#intent.md`, gives `FileNotFoundError`
- a `notes.md` that is not UTF-8 gives `UnicodeDecodeError`
- a directory named `x.md` gives `IsADirectoryError`

The first is what an Emacs lock file looks like, and is the most realistic of the three. The other two are rare.

## Proposed outcome

- None of the three cases ends in a traceback.
- When a document cannot be read, the message names its path.

## Affected users and systems

People who run `asdlc document check` on a repository, and whatever else reads the documents under `intent/`.

## Constraints

- Documents that can be read are still linted as before.

## Open questions

### Q1: Which of these entries should be passed over in silence, and which reported?

### Q2: What exit status does a document that cannot be read give?
