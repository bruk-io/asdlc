---
kind: intent
author: Bruk Habtu
---
# Intent: The test of lines handed over after an interrupt passes on a busy machine

## Problem

On 2026-12-25, `just check` gave one failure in `tests/io/test_eval_runs.py::test_an_interrupted_run_hands_over_each_line_not_yet_handed_over` on a change that did not touch that code: it got `['a']` where it expects `['a', 'b', 'c']`. The file then passed when run alone, 34 of 34. The test is new that day. Whether the test or the code it checks is at fault is not known.

## Proposed outcome

- Every line a run wrote before it was interrupted is handed over, and the test of it gives the same result on a busy machine as on an idle one.

## Affected users and systems

Anyone running `just check`, and anyone who interrupts `asdlc eval start`.

## Constraints

- No check or test is weakened.

## Open questions

### Q1: Is it the test or the code that loses the lines?
