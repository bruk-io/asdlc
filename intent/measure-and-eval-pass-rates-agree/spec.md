---
kind: spec
---
# Spec: measure list's eval pass rate disagrees with eval show when runs were skipped after a refusal

## Requirements

### R1: `asdlc measure list` counts each run of a suite that was skipped after a refusal as a run that did not pass

A suite is what one `asdlc eval start` came to. The skipped runs are those it was asked for and did not make because their case had been refused.

### R2: For a record holding one suite in which runs were skipped after a refusal, `asdlc measure list` gives the eval pass rate `asdlc eval show` gives

A record in which one case passed 3 times and another was refused once, with 6 runs asked for, gives 50% in both. When the record holds more than one suite, the value is over every run asked for in all of them (C1).

### R3: `asdlc measure show eval-pass-rate` lists each skipped run that the value counts, as not passed

`measuring-asdlc.R3`, which stays in force, has `measure show` print the changes a value was worked out from.

### R4: For a record holding one suite that was interrupted, `asdlc measure list` gives the eval pass rate `asdlc eval show` gives

The runs the command did not reach count as runs that did not pass, and `asdlc measure show eval-pass-rate` lists them as R3 says. A suite with no line at all is in neither figure.

## Design

Today `eval_start` in `src/asdlc/cli.py` skips the rest of a refused case's runs and writes no line for them. `suites` in `src/asdlc/domain/evals.py` divides a suite's passes by the `asked` that each of its lines holds, so `eval show` counts them. `_measures` in `src/asdlc/cli.py` makes one change for each line, and `eval-pass-rate` in `src/asdlc/domain/measures.py` is the share of those changes that passed, so `measure list` does not.

**Counting.** `src/asdlc/domain/evals.py` gains a function that takes the recorded runs and gives, for each suite, its runs and one entry that did not pass for each run asked for that has no line. `_measures` makes its changes from that. `src/asdlc/domain/measures.py`, `suites` and `eval start` are not changed, and nothing is added to the record.

**What a skipped run shows.** The record does not name the case of a run that has no line, so `measure show` lists it as `not recorded`. Its time is that of the last line of its suite, which `--since` goes by.

**Other runs with no line.** A run the command never reached, because it was interrupted, has no line either, and `eval show` counts it as not passed. The function above counts it the same way (R4, C2). A suite that is still running reads the same way until it ends, in both commands. A suite with no line at all is in neither command's figure.

The tests are of the function, on plain data, in `tests/domain`, and one of the two commands on one record beside those in `tests/test_eval_start.py`.

## How each constraint in the intent is met

The intent names no constraints.

## Open questions from intent

### Q1: `measure list` pools every suite and `eval show` gives one row for each. When there is more than one suite, what should agree between them?
- answer: carried

Carried to C1, where it is decided: the runs asked for, pooled.

### Q2: Should a suite that was interrupted be counted the same way?
- answer: carried

Carried to C2, where it is decided: yes, counted the same way.

### Q3: What should happen to suites already recorded with runs missing?
- answer: carried

Carried to C3, where it is decided: counted the new way.

## Areas of concern

### C1: With more than one suite, the one figure need not match any row
- owner: asdlc-loop

`measure list` gives one value from every run, and `eval show` gives one row for each suite. Proposed: `measure list` keeps pooling, over every run asked for in every suite, so that its value is the passes of all the rows of `eval show` over the runs asked for in all of them. A suite of more runs weighs more. The other readings are the mean of the rows' rates, or the newest row's rate, and either would change what `measure show` can list behind the value. R1 to R3 hold with any suite count; R2 promises equality for one suite only.

**Decided 2026-12-25 by an agent in the owner's place:** `measure list` keeps pooling every run asked for in every suite.

Reason: it is the only reading under which `measure show` can list the runs behind the value, and it changes nothing else about how the value is worked out.

Not taken: the mean of the rows' rates, or the newest row's rate.

### C2: An interrupted suite's unreached runs would lower the pooled rate
- owner: asdlc-loop

The intent's outcome speaks of runs skipped after a refusal. Proposed: count the runs an interrupted `eval start` did not reach as not passed too, as `eval show` does, since the two commands would otherwise still disagree on the same record. The cost: stopping a suite by hand lowers `eval-pass-rate` although the agent did nothing wrong. `interrupted-eval-run-recorded`, accepted and not yet built, records the run that was under way and leaves those not yet started without a line.

**Decided 2026-12-25 by an agent in the owner's place:** count an interrupted suite's unreached runs as not passed (R4).

Reason: `eval show` counts them already, and the number can only read lower, so a rate is never flattered.

Not taken: filling in only suites that hold a `refused` line, which leaves the two commands disagreeing on an interrupted suite.

### C3: Counting suites already recorded changes a value people may have read
- owner: asdlc-loop

Every line already holds how many runs its suite was asked for, and measures are worked out when asked for (`measuring-asdlc.R2`). Proposed: count suites already recorded the new way, without rewriting the record. Their `eval-pass-rate` then reads lower than it did, never higher. The other choice is to apply the count only to suites begun after the change, which leaves the two commands disagreeing on older records.

**Decided 2026-12-25 by an agent in the owner's place:** count suites already recorded the new way, without rewriting the record.

Reason: it needs no new field and no rewrite, and an older rate only reads lower, as `eval show` has read it all along.

Not taken: applying the count only to suites begun after the change.
