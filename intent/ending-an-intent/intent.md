---
kind: intent
author: Bruk Habtu
---
# Intent: An accepted intent can be ended

## Problem

asdlc has no state for an ended intent. A later spec can retire or replace requirements one at a time, but an intent and its tasks cannot be ended. One that nobody means to build reads the same as one that is still wanted: its requirements stay in force, and its tasks that nobody has started read as waiting or ready, and a ready one can be started.

The nearest thing today is an `archive/<slug>` branch that moves or deletes the intent's documents. A person's merge of it leaves who and why in git, and takes its tasks and requirements off the lists. But asdlc cannot show the intent as ended, and does not stop its slug, and so its requirement ids, from being used again. A requirement that its spec replaced or retired in another intent is in force again, and `asdlc document check` reports nothing about that. The check does fail where another intent still names it, as a parent or in `replaces` or `retires`.

## Proposed outcome

- A person can end an accepted intent that will not be built, or that no longer applies.
- An ended intent can still be read, with who ended it and why.
- An ended intent, its tasks and its requirements no longer read as work to do or as in force.
- No new work is started under an ended intent.
- An ended intent's slug and requirement ids are not used again.

## Affected users and systems

- Whoever accepts intents.
- asdlc: its documents, commands and guard.

## Constraints

- An intent is ended only by a person's merge.

## Open questions

### Q1: Is ending an intent that was never built the same act as ending one that was built?

### Q2: What happens to requirements that are already built when their intent is ended?

### Q3: What happens to a task that is claimed or in review when its intent is ended?

### Q4: What happens to the child intents of an intent that is ended?

### Q5: What happens to the requirements in other intents that an ended intent's spec replaced or retired?

### Q6: What must not break?

### Q7: How will the requester judge that it worked?
