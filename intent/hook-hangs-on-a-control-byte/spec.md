---
kind: spec
---
# Spec: A hook never ends on an input that is one control byte

## Requirements

"The one byte" is an input of which `plugins/asdlc/scripts/run-gate` holds a single 0x01 byte and nothing else. "A broken install" and "a repository that uses asdlc" are as in the spec of `broken-install-refuses-only-pushes`.

### R1: The `merge` and `guard` gates refuse the one byte, without waiting for the hook's time limit, and say why

`run-gate merge` and `run-gate guard` exit 2 and write the reason to stderr, in any repository or none, whether the install works or is broken.

### R2: The `write` gate refuses the one byte, without waiting for the hook's time limit, and says why

`run-gate write` exits 2 and writes the reason to stderr.

### R3: With a broken install, any other call whose tool name, or whose Bash command, cannot be read out of the hook's input is judged on the whole input
- replaces: broken-install-refuses-only-pushes.R4

This is about `merge` and `guard`. "Any other" means any input but the one byte, a single 0x01 byte and nothing else, which R1 covers. Such a call is refused when its input holds `merge`, `push`, `git/refs` or `AutoMerge`, in those letter cases, in a repository that uses asdlc.

### R4: In a repository with no `intent/` on its `main`, nothing is refused, except an input that is a single 0x01 byte and nothing else
- replaces: unaccepted-work-on-main.R12

R1 and R2 refuse that input.

## Design

`called()` and `written()` in `plugins/asdlc/scripts/run-gate` each run an awk program whose record separator is 0x01. The one byte is one empty record. `split` then gives no pieces, and the loop that waits for the last piece never reaches it.

`run-gate` compares the input it has read with the one byte before anything else, and when they are the same it says that the input is a single control byte that cannot be judged, and exits 2 (R1, R2). Neither awk program is then given that input, so neither changes. The check comes before the folder's command is asked, so the answer does not depend on the install. The comment at the head of `run-gate`, which says when a call is refused, gains this exception (R4).

Every other input takes the path it takes today, so an input that cannot be read is still judged on the whole input by `merge` and `guard` (R3).

This was run on macOS (awk version 20200816) against `main` at 924916a, with a stand-in for the folder's command that exits 1:

- `merge`, `guard` and `write` were each still running after five seconds on 0x01, on 0x01 and a newline, and on a NUL and 0x01. The shell's `$(cat)` leaves only the 0x01 byte in all three.
- All three ended on an empty input, on two 0x01 bytes, and on 0x01 before or after an `x`.

A working install does not avoid the hang. `asdlc hook run` exits 1 on 0x01 for `merge`, `guard` and `write`, and `run-gate` then goes on to the same awk programs.

The other hooks in `hooks.json` do not go through `run-gate`. `asdlc hook run lint`, `grant` and `revoke` ended on 0x01 with an error, and are not changed.

From reading the script, the one byte is the only input on which either loop fails to end. That is a reading, and not a proof for every input.

The proof is in `tests/test_gate.py`: each of the three gates is given the one byte with a time limit, so that a hang fails the test and does not stall the suite, and must exit 2 with the reason.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| A call that is refused today is still refused. | R1 and R2: the one byte, refused today by the time limit (C1), is still refused. Every input that `run-gate` answers today gets the same answer. |

## Open questions from intent

## Areas of concern

### C1: Today's time limit refuses this input, so answering it must not let it through
- owner: Bruk Habtu

`hooks.json` gives the `merge`, `guard` and `write` hooks a time limit of 60 seconds and `"onFailure": "block"`. Claude Code's hooks documentation says that such a `PreToolUse` hook that times out blocks the call. So a call whose input is the one byte is refused today, by the time limit. This was read in the documentation and not tried in a session.

`broken-install-refuses-only-pushes.R4` has an input that cannot be read judged on the whole input, and the one byte holds no merge and no push, so under R4 `merge` and `guard` would let it through. The constraint says that a call refused today is still refused.

**Decided 2026-12-26 by the owner's delegate:** the constraint stands. `merge`, `guard` and `write` refuse the one byte, promptly and with a reason (R1, R2), and R3 replaces R4 with the same rule and this one exception. R4 does the same for `unaccepted-work-on-main.R12`.

The refusal is in any repository, as today's time limit is. `broken-install-guards-from-subfolders.R3` is about a merge or a push, which the one byte is not, and stays in force. Claude Code sends JSON, so this is not an input it is known to send.

Not taken: letting it through, as any other unreadable input with no merge or push in it.
