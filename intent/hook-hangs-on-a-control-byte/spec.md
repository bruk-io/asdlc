---
kind: spec
---
# Spec: A hook never ends on an input that is one control byte

## Requirements

### R1: The `merge` and `guard` gates end on an input that is one 0x01 byte, and do not refuse it

`run-gate merge` and `run-gate guard` exit 0 and say that the command was not checked, as they do today for two 0x01 bytes. See C1.

### R2: The `write` gate ends on an input that is one 0x01 byte, and refuses it

`run-gate write` exits 2 and says why, as it does today for two 0x01 bytes.

## Design

`called()` and `written()` in `plugins/asdlc/scripts/run-gate` each run an awk program whose record separator is 0x01. An input that is that byte alone is one empty record. `split` then gives no pieces, and the loop that waits for the last piece never reaches it. Both programs exit 1 on an empty record, as they already do when the input is not one record. Nothing else in the script changes.

What follows is the path each gate already takes for an input it cannot read:

- `merge` and `guard` search the whole input for the words of a merge or a push, as `broken-install-refuses-only-pushes.R4` requires, find none and let the call through.
- `write` knows no branch and no repository, so it refuses.

This was run on macOS (awk version 20200816) against `main` at 924916a, with a stand-in for the folder's command that exits 1:

- `merge`, `guard` and `write` were each still running after five seconds on 0x01, on 0x01 and a newline, and on a NUL and 0x01. The shell's `$(cat)` leaves only the 0x01 byte in all three.
- All three ended on an empty input, on two 0x01 bytes, and on 0x01 before or after an `x`.

A working install does not avoid this. `asdlc hook run` exits 1 on 0x01 for `merge`, `guard` and `write`, and `run-gate` then goes on to the same awk programs.

The other hooks in `hooks.json` do not go through `run-gate`. `asdlc hook run lint`, `grant` and `revoke` ended on 0x01 with an error, and are not changed.

From reading the script, the empty record is the only input on which either loop fails to end. That is a reading, and not a proof for every input.

The proof is in `tests/test_gate.py`: each of the three gates is given the one byte with a time limit, so that a hang fails the test and does not stall the suite.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A call that is refused today is still refused. | Not met for `merge` and `guard` on this input, see C1. Every input that `run-gate` answers today gets the same answer. |

## Open questions from intent

## Areas of concern

### C1: Today's time limit refuses this input, and answering it lets it through
- owner: Bruk Habtu

`hooks.json` gives the `merge`, `guard` and `write` hooks a time limit of 60 seconds and `"onFailure": "block"`. Claude Code's hooks documentation says that such a `PreToolUse` hook that times out blocks the call. So a call whose input is 0x01 is refused today, by the time limit. This was read in the documentation and not tried in a session.

Two things then cannot both hold for `merge` and `guard`:

- The constraint says that a call refused today is still refused.
- `broken-install-refuses-only-pushes.R4` has an input that cannot be read judged on the whole input, and 0x01 holds no merge and no push. `broken-install-guards-from-subfolders.R3` also says that no merge or push is refused in a repository that does not use asdlc, while today's time limit refuses this input in any repository.

The proposal is the one R1 states: let it through, as any other unreadable input with no merge or push in it. Claude Code sends JSON, so this is not an input it is known to send, and the constraint would be read as being about calls it does send.

The other choice is for `merge` and `guard` to refuse the empty record. That keeps the constraint where the repository uses asdlc, and needs a new requirement that replaces `broken-install-refuses-only-pushes.R4` with the same rule and this one exception.

`write` is not affected: it is refused today and stays refused.
