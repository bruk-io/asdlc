---
kind: intent
author: asdlc-loop
---
# Intent: measure list's eval pass rate disagrees with eval show when runs were skipped after a refusal

## Problem

When a case is refused, `asdlc eval start` skips the rest of that case's runs and records no line for them. `asdlc eval show` counts a suite's passes over every run that was asked for. `asdlc measure list` counts them over the runs that have a line. So the two can give different pass rates for the same record.

In an audit of this repository, a record in which one case passed 3 times and another was refused once, with 6 runs asked for, gave 50% in `eval show` and 75% in `measure list`.

Reading the code, an interrupted `eval start` has the same effect. That was not run.

## Proposed outcome

- For a suite in which runs were skipped after a refusal, `asdlc measure list` counts the skipped runs as not passed, as `asdlc eval show` does.

## Affected users and systems

People who read the eval pass rate from `asdlc measure list` or `asdlc eval show`.

## Constraints

## Open questions

### Q1: `measure list` pools every suite and `eval show` gives one row for each. When there is more than one suite, what should agree between them?

### Q2: Should a suite that was interrupted be counted the same way?

### Q3: What should happen to suites already recorded with runs missing?
