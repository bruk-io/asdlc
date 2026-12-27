---
kind: intent
author: Bruk Habtu
---
# Intent: The eval start tests pass on a busy machine

## Problem

On 2026-12-25, with a load average of about 90, `just check` gave two failures in `tests/test_eval_start.py` (`test_a_run_that_does_not_fails[...changed other.txt]` and `test_the_checks_get_no_variable_the_person_exported`) on a change that did not touch that code. The file then passed on a rerun, 21 of 21. The cause is not confirmed.

## Proposed outcome

- The suite gives the same result on a busy machine as on an idle one.

## Affected users and systems

Anyone running `just check`.

## Constraints

- No check or test is weakened.

## Open questions

### Q1: Is load the cause?
