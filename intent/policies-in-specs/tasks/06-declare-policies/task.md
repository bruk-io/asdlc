---
kind: task
step: 6
delivers: [R16, R17]
depends: [02-check-the-list, 05-skill-and-case]
size: 2
---
# Task: This repository declares its policies

## What to build

Step 6 of the plan, on top of task 02, so that `document check` judges the list, and of task 05, because the check of R17 writes a spec with the changed skill.

- `.asdlc/policies.md` (new): the table of the spec's R1 with eight rows, each owned by Bruk Habtu and none retired: `claudecode-authoring:authoring-agents`, `claudecode-authoring:authoring-hooks`, `claudecode-authoring:authoring-memory`, `claudecode-authoring:authoring-mods`, `claudecode-authoring:authoring-rules`, `claudecode-authoring:authoring-skills`, `claudecode-authoring:choosing-extension-types` and `claudecode-authoring:wrapping-api-calls`. `reviewing-extensions` is left out (the spec's C8).
- `.claude/settings.json` (new): names the `knowhere` marketplace (the GitHub repository `bruk-io/knowhere`) and enables `claudecode-authoring@knowhere`. It sets no `permissions` or `env`, which `settings_problem` in `src/asdlc/domain/evals.py` refuses for an eval run.
- `README.md`: give the command each contributor runs, `claude plugin install claudecode-authoring@knowhere --scope project`.

Two things from the spec's C3 go with this task. Enabling the plugin does not install it, so until a contributor runs the command their specs name the policies as unread. The settings also reach a replayed eval, which loads the project's settings, and what they do to a run has not been tried. C3 also asks the owner to confirm that `bruk-io/knowhere` is meant to stay public: say so in the pull request for the owner to answer.

## Done when

- `uv run asdlc policy list` prints the eight names, each with Bruk Habtu.
- `.claude/settings.json` names the marketplace and enables the plugin, and sets no `permissions` or `env`.
- `README.md` gives the install command.
- A person has installed the plugin with that command in a trusted checkout, seen the eight skills in a session, then written a spec there and seen the policies loaded (R17).
- The pull request puts C3's question about `bruk-io/knowhere` to the owner.
- `just check` passes.
