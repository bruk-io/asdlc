---
kind: intent
author: Bruk Habtu
---
# Intent: Take any COBOL system to a proven modern rebuild

## Problem

A COBOL system's rules are only in its code, so a rewrite cannot be trusted: nobody can say what the old one does, or show that the new one does the same.

One system has just been rebuilt and proven by hand. The original was compiled and run, the same keys were typed into it and into the rebuild, and every screen, file, record and print was compared. That worked, but the tools for it were made for that one system and thrown together, and how the work was split and briefed was in one session's notes.

## Proposed outcome

- For a new COBOL system, one command shows whether the rebuild does what the original does.
- What the original does is written down as requirements, and each one is proven by a case.
- Behaviour that looks like a fault is kept until a person decides, and a decided difference is told from a mistake.
- The score comes from cases the builders never saw.
- Claude knows how to map a system, split it, and brief those who build and those who test.

## Affected users and systems

Anyone with a COBOL system to replace. Those who build and test a rebuild with asdlc.

## Constraints

- Nothing from the system the method was proven on goes into asdlc: no source, copybook, file layout, message, screen, specification or test case. It is GPL version 2 only, and asdlc is MIT.
- click stays the only runtime dependency.
- A difference is never hidden.
- `just check` passes on a machine with no COBOL compiler.

## Open questions

### Q1: How is the terminal's screen worked out without a third-party package?

### Q2: Where are the hidden cases kept?

### Q3: What stands in for the original where it cannot run?
