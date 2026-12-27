---
kind: intent
author: asdlc-loop
---
# Intent: With showUntrackedFiles=no, task stop marks a pull request ready while a needed file is unpushed

## Problem

With git's `status.showUntrackedFiles` set to `no`, `asdlc task stop` does not see untracked files. It can then mark a pull request ready for review while a file the checks need is in the checkout and was never pushed.

An audit reproduced this at 202700b. With the setting on and main's check `test -f api/helper.py`, `api/status.py` was committed and `api/helper.py` left untracked. `asdlc task stop` exited 0 with `ready`, the pull request was no longer a draft, and the pushed branch had no `api/helper.py`.

`building-a-task` R4, R14 and R17 say untracked files count unless git ignores them, and the audit found no known limit that covers this setting. It takes a setting the user has changed from git's default.

## Proposed outcome

- With `status.showUntrackedFiles=no`, `asdlc task stop` refuses a checkout that has an untracked file git does not ignore.
- With that setting, a check that leaves such a file behind counts as failed.
- With that setting, `asdlc task start` refuses such a checkout too.

## Affected users and systems

Anyone who has `status.showUntrackedFiles=no` in git's configuration and builds tasks with asdlc.

## Constraints

- A file git ignores does not count as uncommitted.
- asdlc does not change the user's git configuration.

## Open questions
