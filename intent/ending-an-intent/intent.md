---
kind: intent
author: Bruk Habtu
---
# Intent: An accepted intent can be ended

## Problem

An accepted intent has no end other than being built. One that nobody means to build reads the same as one that is still wanted: its requirements stay in force, and its tasks, when it has any, read as ready and can be started.

The only way to take a whole intent out today is an `archive/<slug>` branch that moves or deletes its documents. Its requirements then leave the list altogether, replaced and retired ones included, and asdlc does not stop its slug, and so its requirement ids, from being used again.

## Proposed outcome

- A person can end an accepted intent that will not be built, or that no longer applies, and it is ended only by a person's merge.
- An ended intent can still be read, with who ended it and why.
- An ended intent, its tasks and its requirements no longer read as work to do or as in force.
- No new work is started under an ended intent.
- An ended intent's slug and requirement ids are not used again.

## Affected users and systems

- Whoever accepts intents.
- asdlc: its documents, commands and guard.

## Constraints

## Open questions

### Q1: Is ending an intent that was never built the same act as ending one that was built?

### Q2: What happens to requirements that are already built when their intent is ended?

### Q3: What happens to a task that is claimed or in review when its intent is ended?

### Q4: What happens to the child intents of an intent that is ended?

### Q5: The accepted version 1 intent "an intent can be closed" asked that a finished intent close only when a person has judged its outcomes against what was built. Is that still wanted?

### Q6: What must not break?

### Q7: How will the requester judge that it worked?
