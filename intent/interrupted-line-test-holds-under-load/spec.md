---
kind: spec
---
# Spec: The test of lines handed over after an interrupt passes on a busy machine

## Requirements

### R1: The test of lines handed over after an interrupt passes when its program is slow between writes

With a wait of one to five seconds added between any two of the program's writes, `test_an_interrupted_run_hands_over_each_line_not_yet_handed_over` still passes.

### R2: Every line a program wrote before it was interrupted is handed over

This is so when the lines had been read from the program's output and when they had not, and for an unfinished last line.

### R3: That test fails when the lines not yet handed over are not handed over after an interrupt

With the loop that hands them over taken out of `run`, the test fails, however the lines were split across reads.

## Design

The fault is in the test. It runs `sh -c "printf 'a\nb\nc'; sleep 60"` and its comment says this is one write, so all three lines are there when the first is handed over. It is not one write. `/bin/sh` on the machine this was looked at is bash, and with a socket that keeps write boundaries as its output, that `printf` gave three: `a\n`, `b\n` and `c`. `run` reads the output while the program is still writing it, so it can read `a` alone. The test then raises the signal, `run` kills the program before `b` and `c` are written, and the test gets `['a']`. With a one-second sleep added after the first line, `run` handed over `['a']` in the one run made, and with the script as it is it handed over `['a', 'b', 'c']`.

`run` in `src/asdlc/io/evals.py` already meets R2 as read: when interrupted it kills the program and its process group, then reads the whole output file and hands over every line past those it had counted. It does not change.

`tests/io/test_eval_runs.py` changes, in that one test:

- The program writes all its lines, then makes a marker file, then sleeps.
- `refused`, on the first line, waits for the marker file and only then raises the signal. The wait has a deadline of at least 20 seconds, within the 30 the run is given, and the test fails when the marker never appears.
- The comment that says "One write" goes.
- The assertion stays `handed == ["a", "b", "c"]`.

The interrupt then always comes after all three lines are written, however they were split across writes and reads. If `run` had read only `a`, `b` and `c` come from the hand-over after the interrupt. If it had read all three, the held signal still ends the loop after `a`, so `b` and `c` come from there too.

No test is added for the unfinished last line in R2: `c` has no newline, so this test covers it.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| No check or test is weakened. | R3, and the design keeps the test's assertion and adds no retry, skip or longer expected result. |

## Open questions from intent

### Q1: Is it the test or the code that loses the lines?
- answer: answered

The test, from the code and the two runs described in the design. The program is killed before it has written `b` and `c`, so there is nothing for the code to lose. The failure of 2026-12-25 itself was not reproduced under load: the same result, `['a']`, was produced by delaying the writes.

## Areas of concern
