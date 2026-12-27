---
kind: plan
---
# Plan: A hook never ends on an input that is one control byte

## Files that change

- plugins/asdlc/scripts/run-gate
- tests/test_gate.py

## Order of work

### Step 1: Refuse the one byte before the input is read
- delivers: R1, R2, R3, R4

In `plugins/asdlc/scripts/run-gate`, straight after `input=$(cat)`, compare the input with a single 0x01 byte. When they are the same, write the reason to stderr and exit 2, before the folder's command is asked. The awk programs in `called` and `written` do not change. Say this exception in the comment at the head of the script.

In `tests/test_gate.py`, give the one byte to `merge`, `guard` and `write` with a time limit that kills the whole process group, so that a hang fails the test and leaves no awk running.

## Risks

- A comparison that matches more than the one byte refuses calls that are answered today. One that matches less leaves the hang.
- `/bin/sh` is bash 3.2 on macOS, which uses the byte 0x01 itself, so the comparison is checked by tests and not by reading.

## Proof

- R1: the one byte, alone, before a newline and after a NUL, is refused by `merge` and `guard` with the reason, within the time limit, with a missing, failing and working command, in a repository that uses asdlc and in none.
- R2: the same for `write`.
- R3: inputs near the one byte that hold a push are still refused by `merge` and `guard`, and one with no merge or push is still let through.
- R4: the cases of R1 and R2 outside a repository, and the tests already there that let calls through where there is no `intent/`.

`just check` exits 0.
