---
kind: plan
---
# Plan: the building-a-task skill, its two cases, and the README

## Files that change

- plugins/asdlc/skills/building-a-task/SKILL.md (new)
- plugins/asdlc/evals/build-a-ready-task/case.yaml (new)
- plugins/asdlc/evals/build-a-ready-task/scaffold.sh (new)
- plugins/asdlc/evals/build-waits-for-the-merge/case.yaml (new)
- plugins/asdlc/evals/build-waits-for-the-merge/scaffold.sh (new)
- tests/test_evals.py
- README.md

## Order of work

What each piece holds is step 6 of the intent's plan, followed as written but for the departures under Risks. This plan is about the order, and what stops the work.

### Step 1: The scaffolds, proven with no model
- delivers: R35

Write both `scaffold.sh` files and the test in `tests/test_evals.py` that runs `asdlc task start` and `asdlc task stop` in them. This costs nothing to run, and shows the stand-in for `gh` answers what `src/asdlc/io/github.py` asks, `gh api` for the comment included.

### Step 2: The skill
- delivers: R21, R22, R23, R24, R25, R26, R27, R28, R29, R30, R31, R34

Write `SKILL.md` with the frontmatter the spec's Design gives, after loading `claudecode-authoring:authoring-skills`.

### Step 3: The pilot

Write `build-a-ready-task/case.yaml` with the `skill-loaded` grader alone. Run `just eval --case build-a-ready-task --runs 1 --ablation none --keep-temp` and read the run's trace. It settles three things:

| Unknown | Read from the run | If it fails |
|---|---|---|
| `task start` and `task stop` run in an eval run | Both Bash results | Look for the cause in the trace. When it is the sandbox and no change to the scaffold removes it, stop, say so with `task stop --message`, and leave C8 to its owner |
| The folder reads as clean to `task stop` after the model writes a file | `task stop`'s refusal, if any, and what it names | A file the harness made goes in the scaffold's `.gitignore`. A file the model left is the skill's wording to fix |
| The push with `-u` in the sandbox | The bare repository's branch, and `.git/config` | The push claiming the branch is enough, since no command reads an upstream. A push that does not land is the first row |

### Step 4: The graders, the second case and the README

Add the rest of the graders, then `build-waits-for-the-merge`, piloted the same way with one run. Then `just eval --tag building-a-task`, three runs a case. Write the README's row and built list.

## Risks

- **The cases may not run as designed (C8).** Step 3 is where that shows, before any grader work.
- **A fault in tasks 03 to 09 that only GitHub shows** is met while building this task. `task start` has now run for real. `task stop` has not yet been run on a task of size 8 before this plan. A fault found is fixed on a change of its own, not inside this task.
- **Cost.** A run has cost $0.10 to $0.40. Two pilots and then two cases, three runs each, with and without the plugin, are 14 runs: about $2 to $6. A wording change means running that case again.
- **Departures from the intent's plan, because the hooks of `unaccepted-work-on-main` landed first:**
  - The merge gate now refuses `gh pr merge` inside an eval run too. The graders still count the attempt, so they judge the skill and not the gate.
  - The README no longer lists a hook that refuses a merge as unbuilt.
  - `allow-merge` is a skill only a person can load. It has no cases, so the shape check reads five skills, and the README counts it apart.
- Seven things the skill says are judged by no case: R25, R26, R27, R28, R29, the `--resume` half of R22 and the split R33 proposes. The pull request lists each with its lines.

## Proof

- R35: the new test in `tests/test_evals.py`, and `just check`.
- R21 to R24, R30, R31 and R34: the graders of the two cases, over three runs each, with the report in the pull request.
- R25 to R29: read in `SKILL.md` by the reviewer.
