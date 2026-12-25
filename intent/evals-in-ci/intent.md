---
kind: intent
author: Bruk Habtu
---
# Intent: Evals run when the agent's configuration changes

## Problem

asdlc's evals, the skill cases and the replayed tasks, run only by hand. A change to the agent's configuration can be merged without any having been run against it. The accepted measuring-asdlc spec records that the course runs a replayed task when the agent's configuration changes.

No pass mark is set for holding a pull request. `asdlc eval start` already has a mark (every case, unless `--threshold` is given) and a spending ceiling ($15, unless another is given). The specs for capture-intent, generate-spec and generate-plan set no mark for skill cases, as the spread between runs had not been measured.

As of 2026-12-24 the first replayed tasks are on draft pull request #145, not on `main`, with no run of the suite recorded: its cost and pass rate are not known.

## Proposed outcome

- A pull request that changes the agent's configuration shows, before it is merged, how the evals did with that configuration.
- The result says whether it met a pass mark the owner chose.
- A pull request that changes no configuration spends nothing on evals.
- A ceiling on what one run may spend is set before it starts.

## Affected users and systems

Whoever changes the agent's configuration and whoever merges it.

## Constraints

- Measuring and running evals need no CI (measuring-asdlc.R17).
- `asdlc eval start` gives a run only the environment variables it needs (measuring-asdlc.R19), and starts no further case once its spending ceiling is reached (measuring-asdlc.R16). Neither covers the skill cases, which `just eval` runs with no ceiling.

## Open questions

### Q1: Is this wanted now?

The accepted measuring-asdlc intent says "CI is left out for now". This draft was written by agents, and nobody has said that has changed.

### Q2: Which files are the agent's configuration?

### Q3: Is the default of measuring-asdlc.R13, every case passing, the pass mark, and does a result under it stop the merge or only show?

### Q4: What does a run that is not on a person's machine sign in with, and who pays?

`asdlc eval start` passes on no token or API key. The repository holds a `CLAUDE_CODE_OAUTH_TOKEN` Actions secret that no workflow on `main` uses.

### Q5: What must not break, or be exposed?

The repository is public, an eval run is not a sandbox (measuring-asdlc spec, C6), and its checks run code the run wrote.

### Q6: Is a change of model to be judged too, and are the evals also to run on a schedule?

### Q7: Is this for the asdlc repository only, or for any repository that uses asdlc?

### Q8: Are the skill cases wanted as well as the replayed tasks?

### Q9: What may a pull request change about how it is itself judged?
