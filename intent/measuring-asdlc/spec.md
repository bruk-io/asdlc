---
kind: spec
---
# Spec: Know how well asdlc works

## Requirements

### R1: `asdlc measure list` prints one line for each indicator in the design's table, with its stage, whether it is leading or lagging, and its value or why it has none here

### R2: Measures are worked out from git, GitHub and the eval record when asked for, and nothing is stored for them

### R3: `asdlc measure show <name>` prints the changes a value was worked out from

### R4: Plan has values for time to a committed intent, survival rate and changes to an intent after its first spec

### R5: Design has values for time from intent to spec and spec commits after the first plan

### R6: Build has values for the share merged on the first pass, plan accepted to pull request merged, rework cycles, intents whose merged changes match their plan, changes to `CLAUDE.md`, changes merged per week and a new author's time to first merge

### R7: Test and Deploy have values for first-pass CI success, review time, time to first review and time waiting at each gate

### R8: An indicator that needs telemetry, an incident tracker, a deployment or policy skills says which and prints no number, unless the design's table names a stand-in for it, and then the line says it is a stand-in

### R9: An eval case is one real task: a prompt, the commit it starts from, the checks that define an acceptable result, the files it may change and the files added only for grading

### R10: `asdlc eval new <name> --pr <number>` writes a case from a merged pull request

### R11: `asdlc eval start` runs each case in a copy of its own at the starting commit, with today's `CLAUDE.md`, `.claude/` and plugin, and passes a case only when every check passes and nothing outside the files it may change was changed

### R12: An eval run works in a copy with no remote, and `asdlc eval start` itself changes nothing in the person's checkout and pushes nothing

### R13: `asdlc eval start` prints a pass rate, and exits 1 when it is under the threshold: every case passing, unless another is given

### R14: Each run is recorded on the machine with its date, model, plugin version, cost and results

### R15: `asdlc eval show` prints the pass rate over time, and `measure list` reads it from the same record

### R16: `asdlc eval start` runs each case once unless told otherwise, gives each run a spending limit, and starts no further case once the runs have cost $15, or another amount it was given

### R17: Measuring and running evals need no CI

### R18: `asdlc eval start` refuses a case whose checks already pass on the untouched starting commit

### R19: An eval run loads the copy's project settings only, no MCP servers, limited permissions, and only the environment variables it needs

## Design

The course defines one eval suite, in its Test stage. The owner confirmed on 2026-12-24 that this is what "evals per stage" asks for here: the replayed-task suite, with the per-skill cases left as they are.


The indicators and the eval definition are the course's, read on 2026-12-24 from `academy.claude.com/courses/ai-native-sdlc-playbook`: "How you measure whether it worked" in each lesson, and lesson 9, "Continuous evals in CI".

### The indicators

| Stage, lesson | Kind | Indicator | Here |
|---|---|---|---|
| Plan, capture intent | leading | Time from first conversation to a committed intent | computed, from the `Start intent <slug>` commit |
| Plan, capture intent | lagging | Survival rate | computed |
| Plan, capture intent | lagging | Changes to the intent after its first spec | computed |
| Design | leading | Intent commit to spec commit | computed |
| Design | lagging | Spec commits after the first plan commit | computed |
| Build, plan mode | leading | Share merged from the first pass | computed |
| Build, plan mode | leading | Plan approval to merged pull request | computed |
| Build, plan mode | lagging | Rework cycles per change | computed |
| Build, plan mode | lagging | Merged diff still matches the plan | computed, per intent |
| Build, CLAUDE.md | leading | Repeated mistakes `CLAUDE.md` should have caught | stand-in: changes to `CLAUDE.md` |
| Build, CLAUDE.md | lagging | A new member's time to first merged pull request | computed |
| Build, skills | leading | Policy change approved to skill merged | none: no policy skills |
| Build, skills | lagging | Review findings that cite the policy | none: no policy skills |
| Build, parallel sessions | leading | Concurrent sessions while review quality holds | none: telemetry |
| Build, parallel sessions | leading | Share of the day spent steering | none: telemetry |
| Build, parallel sessions | lagging | Changes merged per week, with the rework rate | computed |
| Test, feedback loop | leading | First-pass CI success for agent-written changes | computed |
| Test, feedback loop | lagging | Review time per pull request | computed |
| Test, feedback loop | lagging | Change failure rate | none: incident tracker |
| Test, evals | leading | Eval pass rate over time | computed, from the eval record |
| Test, evals | leading | Incident to permanent eval | none: incident tracker |
| Test, evals | lagging | Regressions caught in CI against those in production | none: incident tracker |
| Deploy, review | leading | Time to first review | computed, when someone other than the author reviews |
| Deploy, review | leading | Review comments resolved without a person | none: one account writes and reviews, so they cannot be told apart |
| Deploy, review | lagging | Defects caught before merge against those escaping | none: incident tracker |
| Deploy, hooks | leading | Time waiting on each approval gate | stand-in: ready to merged, per kind of branch |
| Deploy, hooks | lagging | Gate violations reaching production | none: incident tracker |
| Deploy, CI/CD | leading | Pipeline failures triaged without paging a person | none: deployment |
| Deploy, CI/CD | lagging | DORA measures | none: deployment |
| Maintain | leading | Band breach to an intent | none: deployment |
| Maintain | lagging | Findings that become merged fixes | none: deployment |
| Maintain | lagging | Repeat incidents of the same class | none: incident tracker |

### Measures

- `src/asdlc/domain/measures.py` (new): one table of the course's indicators (stage, lesson, leading or lagging, name), and a pure function for each one that can be computed, over commits and pull request records. It judges nothing: each value comes from timestamps, branch names, files changed, reviews and check results.
- `src/asdlc/io/git.py` gains the commits and merges of `main` with their times and files. `src/asdlc/io/github.py` gains closed and merged pull requests with their timelines, reviews and check runs, over REST.
- `src/asdlc/cli.py` gains `measure list` and `measure show <name>`, each with `--since <date>`. `src/asdlc/presentation/text.py` and `data.py` word them.

Definitions where the course leaves one open:

| Indicator | Here |
|---|---|
| Merged on the first pass | No commit after the pull request was first ready |
| Rework cycles | Times a ready pull request was followed by further commits |
| Diff matches plan | For an intent with every task done: the files its merges changed, outside `intent/`, are the files its plan lists |
| Ready | The `ready_for_review` event on the pull request's timeline, or its opening when it was never a draft |

### Evals

The course's eval is a real task replayed: "20 to 50 real tasks from recent work, each with its expected or accepted outcome", run when the agent's configuration changes. The cases under `plugins/asdlc/evals/` are a different thing, tests of one skill on a made-up repository, and `just eval` still runs those.

- `.asdlc/evals/<name>.yaml` (new) in the repository being measured: `prompt`, `from` (a commit), `checks` (command lines), `may_change` (path patterns) and `grading` (files to take from a commit and add only after the run).
- `asdlc eval new <name> --pr <n>` fills `from` with the commit the pull request left `main` at, the prompt from its task when it has one, and the checks from `.asdlc/checks`, `may_change` from the files it changed, and `grading` from the tests it added or changed, at its merge commit. A person reviews the case.
- `asdlc eval start [<name>]`: for each case, a copy of the repository holding `from` and its history and nothing later, with no remote. Today's `CLAUDE.md` and `.claude/` are copied over it and `.asdlc/evals/` is removed. Then `claude -p` with the prompt, run with `--setting-sources project`, `--strict-mcp-config`, a permission mode and allowed tools that need no prompt, and `--max-budget-usd`, then the `grading` files and the checks, from a copy kept outside the run's folder. `--plugin-dir` is the plugin's folder: `plugins/asdlc` in this repository, and the installed plugin's elsewhere. The checks are first run on the untouched copy with the `grading` files, and a case they pass is refused (R18). `--runs`, `--threshold`, `--max-cost-usd` and `--model` are flags. `eval list` and `eval show` read the cases and the record.
- `src/asdlc/domain/evals.py` (new) decides what passed, the rate and when to stop. `src/asdlc/io/evals.py` (new) makes the copy, runs Claude and the checks, and appends to `.asdlc/eval-results.jsonl`, which git ignores.
- `README.md` describes both.

## How each constraint in the intent is met

The intent states no constraint.

| Constraint | Met by |
|---|---|

## Open questions from intent

### Q1: Is this for the asdlc repository only, or for any repository that uses asdlc?
- answer: carried

Not answered. Carried to C1.

### Q2: What must not break?
- answer: carried

Not answered. Carried to C2.

### Q3: How will the requester judge that it worked, beyond being able to run both?
- answer: carried

Not answered. Carried to C3.

### Q4: What is wanted for a stage that asdlc does not build yet?
- answer: carried

Not answered. Carried to C4.

## Areas of concern

### C1: Which repositories this is for is not known
- owner: Bruk Habtu

Proposed: any repository that uses asdlc. The commands take `--root`, and each repository keeps its own eval cases.

### C2: What must not break is not known
- owner: Bruk Habtu

Proposed: nothing runs or costs money unless asked for, measuring changes nothing, and an eval run changes nothing outside its own copy (R12).

### C3: How success is judged is not known
- owner: Bruk Habtu

Proposed: `measure list` over this repository's history, with three of its values checked by hand, and one run of a first suite of five cases that prints a pass rate.

### C4: Stages asdlc does not build
- owner: Bruk Habtu

Proposed: their indicators are listed and say why there is no number (R8). Nothing is built to produce the data.

### C5: A full eval suite is costly
- owner: Bruk Habtu

A whole task built this way has not been measured. Short nested sessions here have cost about $1 to $3. Decided by the owner on 2026-12-24: five cases, one run each, stopping at $15. The course's 20 to 50 cases are weighed once the cost per case is known.

### C6: An eval run is not a sandbox
- owner: Bruk Habtu

Decided by the owner on 2026-12-24: a run loads project settings only, no MCP servers and limited permissions (R19), and no full sandbox. A run is also given only the environment variables it needs, so secrets exported in the shell do not reach it. A shell command in a run could still read the person's files or use their `gh` login, so R12 holds against accidents only. The flags have not been tried: the plan tries them first, and comes back if a run cannot be isolated this way.

### C7: A task's accepted tests may reject a good answer
- owner: Bruk Habtu

Tests written with the accepted change can depend on names the agent is free to choose differently. Proposed: each check is chosen by a person when the case is written, and a case that fails a good answer is fixed, with the reason in its commit.

### C8: With one maintainer the numbers are anecdotes
- owner: Bruk Habtu

Proposed: print each value with the number of changes behind it, so a value over three changes reads as one.
