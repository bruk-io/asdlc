---
kind: intent
author: asdlc-loop
---
# Intent: Session start deletes any week-old asdlc-* entry in TMPDIR

## Problem

The plugin's session-start script, `plugins/asdlc/scripts/install`, removes every entry directly in `TMPDIR` whose name starts with `asdlc-` and whose modification time is more than a week old, whether or not asdlc made it. An audit of this repository reproduced this at commit 202700b, with an isolated `TMPDIR`:

- An unrelated folder `asdlc-scratch/` holding a file, and an earlier session's copy `asdlc-s1`, were both dated two weeks back.
- Running the script for session `s2` removed both, with no output.

Only the top folder's modification time counts, so by the same rule a session open for more than 8 days can lose the copy of `asdlc` on its `PATH` when another session starts. This follows from the script and was not reproduced on its own.

The unrelated-folder case needs a user's folder named `asdlc-*` directly in `TMPDIR`, which on Linux is mostly `/tmp`.

## Proposed outcome

- Starting a session never removes a file or folder in `TMPDIR` that asdlc did not make.
- Starting a session does not remove the copy that another session still open is using.

## Affected users and systems

People who use the plugin: anyone with their own `asdlc-*` files or folders in `TMPDIR`, and anyone with a session open for more than a week.

## Constraints

- Each session still gets its own copy of `asdlc`, first on its `PATH`.
- The script prints nothing when it works.

## Open questions

### Q1: Should copies that ended sessions left behind still be removed, and after how long?

### Q2: How can the script tell that a session is still open?

### Q3: What should happen to copies already in `TMPDIR` that earlier versions of the script made?
