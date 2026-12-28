---
kind: spec
policies: []
---
# Spec: Rebuild the takings report

## Requirements

### R1: The report has the takings at home and abroad, a line each, and is kept in `takings.txt` and printed

### R2: A zone's takings have room for 999.99, and what is above it is lost

### R3: The job says how many parcels there were, and ends with status 4 when there were none

## Design

`new/parcels.py`, run as `parcels.py takings`. `old/takings.cbl` is the original.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The same `sent.txt` gives the same report as the original. | The cases under `.asdlc/rebuild/cases/`. |
| What looks like a fault is kept until the counter's manager decides on it. | C1 |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: Takings of 1,000.00 or more are printed without their thousands
- owner: The counter's manager

R2: 1,001.50 is printed as 1.50. The original does this without a word, and the rebuild keeps it. Keep or fix?
