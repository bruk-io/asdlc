---
kind: spec
---
# Spec: Specs say which policies they applied

## Requirements

"The skill" is `generating-a-spec`. A "declared policy" is one listed in the repository's `.asdlc/policies.md` (R1), retired or not. A "policy in use" is a declared policy that is not retired.

### R1: A repository declares each of its policy skills, that policy's owner and whether it is retired in `.asdlc/policies.md`

The file holds one table with the columns Skill, Owner and Retired, in that order, and one row for each policy:

```
| Skill | Owner | Retired |
|---|---|---|
| pii-in-logs | Security team | |
| claudecode-authoring:authoring-skills | Bruk Habtu | yes |
```

Retired is empty for a policy in use and `yes` for a retired one. A repository's own skill is named as its folder under `.claude/skills/` is, and a plugin's as `<plugin>:<skill>`, written as plain text with no backticks. A skill that is not listed is not a policy. A repository with no such file, or with a header and no rows, declares none.

### R2: `asdlc policy list` prints each policy in use, with its owner

One line each, in the file's order, the name and the owner separated by a tab. `--json` prints one array of objects with `name` and `owner`, and `-q` prints names alone. With none in use it prints nothing (`[]` with `--json`) and exits 0.

### R3: A list that cannot be read is reported as an error, never taken as empty

A list cannot be read when the file exists and any of these is true: it does not hold exactly one table with that header and its rule of dashes; a row has no name or no owner; a name is not of either form in R1; a Retired cell is neither empty nor `yes`; a name is listed twice. `asdlc document check`, with or without a slug, then reports a finding on `.asdlc/policies.md`, and `asdlc policy list` exits 1. R14 and R15 are not checked until the list can be read.

### R4: `asdlc spec set <slug> --policy <name>` writes the names into the spec's `policies`

`--policy` repeats. The list becomes exactly the names given, in the order given and each once, and with none given it is `[]`. An existing `policies` line is replaced where it is, and a missing one is added under `kind:`. Nothing else in the file changes. It prints the file's path, as `asdlc spec new` does.

### R5: `asdlc spec set` refuses a name that is not a policy in use

It exits 1 and the file is left as it was. It does the same when the list cannot be read or the spec's frontmatter is malformed. A slug with no spec exits 3.

### R6: `asdlc spec set` refuses a spec that is already on `main`

It exits 1 and the file is left as it was. "On `main`" is read from the same ref `asdlc spec new` reads, without fetching. With no repository that has a main it exits 4.

### R7: In a repository with a policy in use, the skill reads each one before it writes the requirements

### R8: The skill records every policy it applied to the spec, with `asdlc spec set`

A policy is applied when what it covers includes something the spec requires or designs. When none does, the spec says `policies: []`.

### R9: With the draft, the skill says of each policy in use whether it was applied, did not apply or could not be read

### R10: Where a policy in use and the intent cannot both be met, the spec has an area of concern naming the policy and its declared owner

### R11: Where two policies in use cannot both be met, the spec has an area of concern naming both and their owners

### R12: A policy in use that the skill cannot read is named in an area of concern, and is not listed as applied

This is what happens when a declared plugin is not installed.

### R13: In a repository with no policy in use, the skill writes a spec as it does without this work

It runs no `asdlc spec set`, the spec has no `policies` line, and nothing is raised about policy.

### R14: `asdlc document check` finds a name in a spec's `policies` that is not declared

Retired policies stay declared, so the specs that applied them stay clean. A repository with no list declares none. The lint hook finds it too.

### R15: `asdlc document check` finds a repository skill that is a policy in use and has no `.claude/skills/<name>/SKILL.md`

The finding is on `.asdlc/policies.md`, and `asdlc document check <slug>` reports it too.

### R16: This repository declares the authoring plugin's skills as its policies, with Bruk Habtu as their owner

The eight skills Claude can load: `authoring-agents`, `authoring-hooks`, `authoring-memory`, `authoring-mods`, `authoring-rules`, `authoring-skills`, `choosing-extension-types` and `wrapping-api-calls`, each as `claudecode-authoring:<skill>`. `reviewing-extensions` is left out, see C8.

### R17: This repository's `.claude/settings.json` names the `knowhere` marketplace and enables `claudecode-authoring` from it

### R18: `asdlc measure list` gives "policy skills are not measured yet" as the reason for `policy-to-skill` and `policy-findings`

Both still print no number. The reason "no policy skills" is gone.

### R19: The skill has an eval case in which a repository's policy conflicts with the intent

## Design

### What merging this decides

| Decision | Instead of |
|---|---|
| A list in `.asdlc/policies.md` says what is a policy and who owns it (C1) | a marker and an owner inside each skill |
| The names are written after the body, by a new `asdlc spec set` | a flag on `asdlc spec new`, which runs before any policy has been read, or writing every declared name whether it applied or not |
| Lint checks a plugin skill's name against the list only (C2) | looking for installed plugins, which CI does not have |
| A policy is retired in the list, not removed from it (C4) | editing accepted specs, which is not done |

No requirement in force is replaced or retired. `generate-spec.R2` still holds, because the frontmatter is written by a command and not typed. `measuring-asdlc.R8` still holds: the two policy indicators name policy skills and print no number.

### The package

- `src/asdlc/domain/policies.py` (new): reads the list, finds what is wrong with it (R3), and decides what `spec set` writes or why it refuses. It checks the header and the number of tables itself, because `table_rows` in `src/asdlc/domain/documents.py` drops the header and returns only the rows.
- `src/asdlc/domain/lint.py`: `library` and `lint` also take, optionally, the declared policies and the names of the repository's skills, as data (R14, R15). Given nothing, they check neither, which is different from an empty list, under which every name in `policies` is a finding.
- `src/asdlc/domain/scaffold.py`: gains a function that writes the `policies` line into a document's frontmatter and leaves the rest as it was (R4).
- `src/asdlc/io/files.py`: reads `.asdlc/policies.md` and says which repository skills exist.
- `src/asdlc/cli.py`: the `policy list` and `spec set` commands. Only `document check` and `hook run lint` read the list and pass it to `library`. Both narrow their findings to `intent/<slug>/`, and both keep those on `.asdlc/policies.md` as well. The other callers of `library` pass nothing and warn about no policy: `intent list`, `intent show`, `requirement list` and `requirement show`, which share `_library` with `document check`, and the `task` and `measure` commands. `spec set` reads, decides, then writes, as `asdlc task start` does. Whether the spec is on `main` is read through `src/asdlc/io/git.py`. `asdlc spec new` does not change.
- `src/asdlc/presentation/text.py` and `src/asdlc/presentation/data.py`: word the policy list.
- `src/asdlc/domain/measures.py`: the reason the two policy indicators print (R18).
- `plugins/asdlc/.claude-plugin/plugin.json`: a new version, so installed copies take the new commands and skill.

The findings are named `policy-list` (R3), `policy` (R14) and `policy-skill` (R15).

### The skill

`plugins/asdlc/skills/generating-a-spec/SKILL.md` gains:

1. After reading the accepted documents, run `asdlc policy list`. With no output, carry on as today (R13). When it fails, stop and say what is wrong with the list (R3).
2. Read each policy: a repository skill from its `SKILL.md`, a plugin skill by loading it (R7, R12).
3. Read the policies against the intent and against each other, alongside the constraints (R10, R11).
4. After the body, run `asdlc spec set` with the policies applied (R8). The skill's existing `asdlc document check <slug>` step follows.
5. With the draft, give the account of R9. It goes in the conversation and the pull request's description, not in a new section of the spec.

### This repository and the example

- `.asdlc/policies.md` (new) and `.claude/settings.json` (new): R16, R17.
- `examples/claims/.asdlc/policies.md` (new) and `examples/claims/.claude/skills/pii-in-logs/SKILL.md` (new). The example spec already names `pii-in-logs` and `just check` checks the example, so it would fail R14 without them.
- `README.md`: its paragraph on `policies` says that a policy skill is one written under `.claude/skills/` and that lint does not check the names. Both stop being true. It will describe the list, the two commands, what lint cannot check, and the command each contributor runs to install the plugin.

### Proof

Each refusal and finding is a unit test under `tests/domain`. `tests/test_cli.py` runs `policy list`, `spec set` and `document check` with and without a list.

A new eval case under `plugins/asdlc/evals/` (R19), tagged `generating-a-spec` and `acts`. Its `scaffold.sh` writes a list with a repository skill that conflicts with the intent, and a plugin skill that the run does not have. Patterns check that `asdlc spec set` ran, that `policies` names the first and not the second, and that a concern names each one with its owner. The existing case `spec-from-an-accepted-intent` gains a pattern that `asdlc spec set` did not run (R13). The skill reads a repository's policy from its file, so the case does not depend on the run loading the workspace's skills.

## How each constraint in the intent is met

There were four specs on `main` when the intent was written. There are now eight, none names a policy, and the first row is met for all of them.

| Constraint | Met by |
|---|---|
| The four specs on `main`, which name no policy, stay valid. | `policies` stays optional, and R14 checks only names that are there. |
| A repository with no policy skills gets its specs as it does today. | R13 and R2. A repository with skills and no list counts as having no policy, see C1. |
| `asdlc spec new` keeps working for someone who passes nothing new. | `asdlc spec new` does not change. The names are written by `asdlc spec set` (R4). |
| The spec skill's three eval cases still pass. | R13: none of the three declares a policy. Shown by `just eval --tag generating-a-spec`. |
| Accepted documents are not edited: the generate-spec intent and its spec stay as they are. | Neither is changed. R6 keeps `spec set` off an accepted spec, and C4 keeps it that way when a policy goes. |
| This work's spec says what it replaces. | "What merging this decides", under Design: it replaces and retires nothing. |
| Running a policy skill against a finished spec as a check of its own is not part of this. | Policies are read while the spec is written (R7). R14 and R15 check names and files, not content. |
| A reviewer that checks a pull request against the policies is not part of this. | Nothing here reads a pull request. |

## Open questions from intent

### Q1: How does a policy's name get into the frontmatter, since the command writes it and the skill may not type it?
- answer: answered

A command writes it: that follows from the code, where the command builds the frontmatter, and from `generate-spec.R2`. Which command is this design's choice: `asdlc spec set` (R4), since the file already exists by the time the policies have been read.

### Q2: How does the spec skill tell a policy skill from any other skill a session happens to have?
- answer: carried

Carried to C1. R1 is written to what C1 proposes.

### Q3: Where is a policy's owner written down?
- answer: carried

Carried to C1. R1 is written to what C1 proposes.

### Q4: Does a skill that comes from a plugin count the same as one in the repository's own `.claude/skills/`, and how would lint find it to check a name?
- answer: carried

Carried to C2.

### Q5: The authoring plugin is not in this repository and is not public. How does a public repository say a policy is its own when others cannot install it?
- answer: carried

Carried to C3. The question's premise no longer holds: GitHub reported `bruk-io/knowhere`, which carries the plugin, as public on 2026-12-24.

## Areas of concern

### C1: A list beside the skills is a second place to keep, and a policy nobody lists is silently not one
- owner: Bruk Habtu

Nothing in the intent or the code says how to mark a policy or where its owner goes. `README.md` says a policy skill is one written under `.claude/skills/`, and the authoring plugin's skills are not. The proposal is one list in the repository. It needs no change to a plugin's own repository, CI can read it, and it gives the owner in one place. The cost is that a policy skill, or one added to the plugin later, is missed until someone lists it. The alternative is a marker and an owner in each skill's frontmatter, which lint could not see for a plugin's skill. If you choose that, R1 to R3 and R14 to R16 change.

### C2: A plugin skill that does not exist can pass lint
- owner: Bruk Habtu

The intent says a name "that is not a skill here is caught by lint", and CI checks a bare checkout with no plugins. For a repository skill both hold (R14, R15). For a plugin skill lint knows only that it is declared, so a misspelt, renamed or removed one passes until a session cannot read it (R12). All of this repository's policies are of that kind, so the outcome is only partly met here. The proposal is to accept that and to count a plugin skill the same as a repository skill everywhere else.

### C3: Declaring the plugin does not install it
- owner: Bruk Habtu

The intent says a session here has the plugin. Claude Code's documentation says a repository's marketplace is registered only once the folder is trusted, and that enabling a plugin there does not install it: each contributor runs `claude plugin install claudecode-authoring@knowhere --scope project`. Until then a spec here says which policies could not be read (R12) and is written without them, and only the person accepting it can decide that is good enough. The proposal is to give the command in `README.md`. The new settings also reach a replayed eval, which loads the project's settings (`measuring-asdlc.R19`), and what they do to a run has not been tried. Confirm too that `bruk-io/knowhere` is meant to stay public.

### C4: Names become strict, and accepted specs cannot be edited
- owner: Bruk Habtu

Removing a row would make every accepted spec that named it fail lint, so a policy is retired in the list and stays there. A repository that already has names in its specs, as the README allowed, fails lint until it lists them. The proposal is to accept that and say so in the README.

### C5: A name in `policies` does not show the policy was followed
- owner: Bruk Habtu

A skill is advisory. `policies` says what Claude recorded, and no check shows that the list is complete or that the spec conforms. The course says a policy that must always hold needs something deterministic behind the skill, and this adds none. The merge of a spec is not a sign-off by a policy's owner unless they are the one merging. A spec records a policy's name and not its version, so a plugin's policy can change under an accepted spec. The proposal is to accept that the person merging the spec is the check.

### C6: The skill reads eight policies before it can say which apply
- owner: Bruk Habtu

Every spec in this repository pays for reading each of the eight skills, including a spec about something else. The cost in time and context has not been measured. The proposal is to take it, and to list fewer skills if it costs too much.

### C7: No eval case shows a plugin's policy being applied
- owner: Bruk Habtu

A case gets only the plugin under test, so the new case shows a repository skill applied and a plugin's skill missing. That this repository's plugin policies load and are applied is shown only by writing a spec here in a live session.

### C8: Which of the authoring plugin's skills are policy is not settled by the intent
- owner: Bruk Habtu

The intent says the authoring plugin is the policy, and R16 lists eight of its nine skills. `reviewing-extensions` is left out on this draft's judgement that it runs a review and sets no rule for what a spec requires or designs. The intent's exclusions of a check of a finished spec and of a pull request reviewer do not settle it. The proposal is the eight. Listing all nine changes R16 alone.
