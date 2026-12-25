---
kind: task
step: 5
delivers: [R7, R8, R9, R10, R11, R12, R13, R19]
depends: [02-check-the-list, 03-spec-set]
size: 5
---
# Task: The spec skill reads, records and reports the policies

## What to build

Step 5 of the plan, on top of tasks 02 and 03. It is a 5, and the plan's riskiest step, because whether the skill reads each policy, records the right names and finds a conflict is a model's behaviour that only paid eval runs show. It is not split: the case is the proof of the skill's change, and a skill lands with its eval cases.

`plugins/asdlc/skills/generating-a-spec/SKILL.md`:

- After reading the accepted documents, run `asdlc policy list`. With no output, carry on as today: no `asdlc spec set`, no `policies` line, nothing raised about policy. When it fails, stop and say what is wrong with the list.
- Read every policy in use before writing a requirement: a repository skill from `.claude/skills/<name>/SKILL.md`, a plugin's skill by loading it.
- Read the policies against the intent and against each other, with the constraints. A conflict is an area of concern that names the policy or policies and the declared owner of each. A policy that cannot be read is named in an area of concern and is not listed as applied.
- After the body, run `asdlc spec set <slug>` with one `--policy` for each policy applied, or none when none applied. A policy is applied when what it covers includes something the spec requires or designs. The skill's `asdlc document check <slug>` step follows.
- With the draft, and in the pull request's description, say of each policy in use whether it was applied, did not apply or could not be read. Add no section to the spec.

Eval cases, under `plugins/asdlc/evals/`:

- `spec-with-a-policy-conflict` (new), a `case.yaml` and a `scaffold.sh`, tagged `generating-a-spec` and `acts`. The scaffold writes by hand an accepted intent, `.asdlc/policies.md`, a repository skill that conflicts with the intent, and a second, plugin policy that the run does not have. Patterns check that `asdlc spec set` ran, that `policies` names the first and not the second, and that an area of concern names each with its owner.
- `spec-from-an-accepted-intent/case.yaml`: add a grader that `asdlc spec set` did not run.

Release a new version so installed copies take the commands and the skill: `plugins/asdlc/.claude-plugin/plugin.json`, `pyproject.toml`, `uv.lock` and the version asserted in `tests/test_cli.py` move together. Take the next free version at the time of building.

Running `just eval` spends money. Pilot the new case with one run first.

## Done when

- The skill's text holds each of the five changes above, including two policies that cannot both be met (R11), which no case shows.
- `tests/test_evals.py` passes on the new case, whose scaffold lints clean.
- `just eval --case spec-with-a-policy-conflict` passes, then `just eval --tag generating-a-spec`, where the three existing cases pass and `spec-from-an-accepted-intent` shows `asdlc spec set` did not run. The pull request holds the report.
- A person has read what the new case's run said with the draft, and each policy is given as applied, did not apply or could not be read.
- The version has moved in all four places.
- `just check` passes.
