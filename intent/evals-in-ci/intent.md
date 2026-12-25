---
kind: intent
author: Bruk Habtu
---
# Intent: Evals run when the agent's configuration changes

## Problem

asdlc's eval cases run only by hand. A change to the agent's configuration can be merged without any case having been run against it, and nobody has said what result such a change should be held to. The course's Test stage asks for the cases to be rerun when the configuration changes, and for a pass mark.

## Proposed outcome

- A pull request that changes the agent's configuration shows, before it is merged, how the cases did with that configuration.
- The result says whether it met a pass mark the owner chose.
- A pull request that changes no configuration spends nothing on evals.
- A ceiling on what one run of the cases may spend is set before it starts.

## Affected users and systems

Whoever changes asdlc's configuration and whoever merges it. asdlc's repository and its pull requests.

## Constraints

- Measuring and running evals need no CI (measuring-asdlc.R17).
- An eval run is given only the environment variables it needs (measuring-asdlc.R19).
- A run of the cases has a spending ceiling and starts no further case once it is reached (measuring-asdlc.R16).

## Open questions

### Q1: Which files are the agent's configuration?

### Q2: What is the pass mark, and does a result under it stop the merge or only show?

### Q3: What does a run in CI sign in with, and who pays?

### Q4: Is a change of model to be judged too, and are the cases also to run on a schedule?

### Q5: Is this for the asdlc repository only, or for any repository that uses asdlc?

### Q6: Are the skill cases wanted here as well as the replayed tasks?

### Q7: What may a pull request change about how it is itself judged?
