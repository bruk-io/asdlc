---
kind: closed
author: Bruk Habtu
---
# Closed: Text in single quotes is not read as a command by the merge gate

## Why

This will not be built. What it gains is only fewer false refusals, and building it this way risks letting a merge through without a grant.

- Step 1, `single_quoted` in `src/asdlc/domain/shell.py`, is on `main`. Nothing in the package calls it.
- Step 2, pull request #613, opened ways past the merge gate. An adversarial check of it judged that no amount of hand testing could show that none remain.

A later attempt needs a design built on a narrow allow-list: name the few forms of command that are read as text, and read every other form as it is read today.
