---
kind: intent
author: Bruk Habtu
---
# Intent: asdlc has the Maintain stage of the playbook

## Problem

asdlc does not have the Maintain stage (stage 6) of Anthropic's AI-native SDLC playbook. `README.md` lists it under what is not built: "**Maintain (stage 6).** Nothing is built: no detection, diagnosis, triage or eval from an incident."

A review of asdlc against the playbook on 2026-12-27 reported the same gap. It found no intent for the stage.

That review paraphrased what the playbook asks of this stage as follows. The paraphrase has not been checked against the course's lesson text, so it is a record of what the review said and not a requirement:

- a version controlled, unit tested detection script, with no model, and response bands
- a diagnosis saved as `intent.md`
- triage by the service owner
- an eval for each shipped incident fix

`asdlc measure list` has measures that show no value and say "needs a deployment" or "needs an incident tracker", among them the three it files under `maintain`: `breach-to-intent`, `findings-fixed` and `repeat-incidents`. The review noted that this wording reads as if only the adopting repository's infrastructure were missing.

## Proposed outcome

- asdlc has the Maintain stage of the playbook. What that has to include, and how it is judged, is not decided: see Q1 to Q3.

## Affected users and systems

- The asdlc plugin and this repository. Who else, and which running systems, is not decided: see Q4 and Q5.

## Constraints

## Open questions

### Q1: What is in scope and what is out: detection, diagnosis, triage, the eval from an incident, or only some of these?

### Q2: What does the playbook's own text ask of this stage, and does the review's paraphrase match it?

### Q3: How will it be judged that this worked?

### Q4: Which systems does the stage watch? asdlc is a command and a plugin, and the measures say a deployment and an incident tracker are needed.

### Q5: Is this for the asdlc repository only, or for every repository that uses asdlc, and who triages there?

### Q6: What must not break?
