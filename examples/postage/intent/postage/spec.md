---
kind: spec
policies: []
---
# Spec: Rebuild the parcel counter

## Requirements

### R1: The menu takes 1 and X, in either case, and says "Choose 1 or X" to anything else

### R2: A field is typed over from its first place, and Return ends it

Escape does nothing. A letter in the weight is refused, a place typed past the end goes over the last one, and Backspace takes away the character before the cursor.

### R3: A parcel costs 2.50 at home and 9.75 abroad, and for each 100 grams begun after the first 500, 0.35 more at home and 1.20 more abroad

### R4: A parcel that is sent adds a line to `sent.txt`: the date, the zone, the weight in grams and the price in cents

### R5: A parcel is sent only on Y, and one with no weight is not priced

The zone is asked for until it is H or A.

## Design

`new/parcels.py`, run as `parcels.py postage`. The rules are functions with no screen in them. `old/postage.cbl` is the original.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The same keys give the same screens and the same `sent.txt` as the original. | The cases under `.asdlc/rebuild/cases/`, which `asdlc rebuild start` types into both. |
| What looks like a fault is kept until the counter's manager decides on it. | Each is an area of concern below. |

## Open questions from intent

The intent has none.

## Areas of concern

### C1: A weight of 125 is taken as 1250 grams
- owner: The counter's manager

R2: the weight is typed over four zeros from the left, so three digits leave the last zero. The original does this, and the rebuild keeps it. Keep or fix?

### C2: The arrow keys, Home, End, Insert and Delete are not rebuilt
- owner: The counter's manager

The original moves within a field by them. Nobody has said whether they are used.
