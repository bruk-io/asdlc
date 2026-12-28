---
kind: plan
---
# Plan: Specs say which policies they applied

## Files that change

- src/asdlc/domain/policies.py (new)
- src/asdlc/domain/lint.py
- src/asdlc/domain/scaffold.py
- src/asdlc/domain/measures.py
- src/asdlc/io/files.py
- src/asdlc/cli.py
- src/asdlc/presentation/text.py
- src/asdlc/presentation/data.py
- tests/domain/test_policies.py (new)
- tests/domain/test_lint.py
- tests/domain/test_scaffold.py
- tests/domain/test_measures.py
- tests/io/test_files.py (new)
- tests/presentation/test_text.py
- tests/test_cli.py
- examples/claims/.asdlc/policies.md (new)
- examples/claims/.claude/skills/pii-in-logs/SKILL.md (new)
- plugins/asdlc/skills/generating-a-spec/SKILL.md
- plugins/asdlc/evals/spec-with-a-policy-conflict/case.yaml (new)
- plugins/asdlc/evals/spec-with-a-policy-conflict/scaffold.sh (new)
- plugins/asdlc/evals/spec-from-an-accepted-intent/case.yaml
- tests/test_evals.py
- .asdlc/policies.md (new)
- .claude/settings.json (new)
- README.md

## Order of work

Terms are the spec's: a declared policy is one listed in `.asdlc/policies.md`, retired or not, and a policy in use is a declared one that is not retired. Every decision goes in `domain` on plain data, reading goes in `io`, wording in `presentation`, and only `cli.py` joins `domain` and `io`. `tests/test_layers.py` holds that.

### Step 1: The list is read and `asdlc policy list` prints it
- delivers: R1, R2

In `src/asdlc/domain/policies.py`, add a frozen `Policy` record (`name`, `owner`, `retired`), the path `.asdlc/policies.md`, and a function that takes the file's text, or None, and returns the policies and the findings. The table is the one in R1. A missing file, or a header with no rows, declares none. The findings have the rule `policy-list` and cover every case in R3: not exactly one table with that header and its rule of dashes, a row with no name or no owner, a name that is neither `<skill>` nor `<plugin>:<skill>`, a Retired cell that is neither empty nor `yes`, and a name listed twice. Do not build the header check on `table_rows` in `src/asdlc/domain/documents.py`, which drops the header.

In `src/asdlc/cli.py`, add the `policy` group with `list`, using the `universal` decorator and `output.listing`, as `requirement_list` does. Read the file with `files.read_text(options.root / ...)`. Print the policies in use in the file's order. With findings, say what is wrong on stderr and exit 1. Word a line (name, tab, owner) in `src/asdlc/presentation/text.py` and the `--json` object (`name`, `owner`) in `src/asdlc/presentation/data.py`. Add `asdlc policy list` to the command table in `README.md`.

### Step 2: `asdlc document check` judges the list and the names in specs
- delivers: R3, R14, R15

Needs step 1. In `src/asdlc/domain/lint.py`, give `library` and `lint` two optional arguments: the declared policies and the names of the repository's skills. With neither given, nothing is checked. An empty list of declared policies makes every name in a spec's `policies` a finding (rule `policy`, on the spec). A policy in use with no `:` in its name and no repository skill of that name is a finding on `.asdlc/policies.md` (rule `policy-skill`). Neither R14 nor R15 is checked when the list cannot be read.

In `src/asdlc/io/files.py`, add a function that gives the names of the folders under `.claude/skills/` that hold a `SKILL.md`.

In `src/asdlc/cli.py`, only `document_check` and `_lint_hook` read the list and pass it on. `_library` also serves `intent list`, `intent show` and the `requirement` commands, so give `document_check` its own read, or give `_library` an argument that only `document_check` sets. Both narrow their findings to `intent/<slug>/`: keep those on `.asdlc/policies.md` as well. The other callers of `library` pass nothing.

In the same change, add `examples/claims/.asdlc/policies.md`, declaring `pii-in-logs`, and `examples/claims/.claude/skills/pii-in-logs/SKILL.md`. The example's `claims-status` spec names that policy, so `just check` fails without them. Rewrite the `policies` paragraph in `README.md`: a policy is what `.asdlc/policies.md` lists, lint checks the names, a plugin's skill is checked against the list only (C2), a policy is retired in the list and not removed (C4), and a repository that already has names in its specs has to list them.

### Step 3: `asdlc spec set` writes the names into a spec
- delivers: R4, R5, R6

Needs step 1. In `src/asdlc/domain/scaffold.py`, add a function that takes a document's text and the names, and writes `policies: [a, b]` (or `policies: []`): an existing line is replaced where it is, a missing one is added under `kind:`, and no other byte changes. In `src/asdlc/domain/policies.py`, add the decision: from the spec's text (or None), whether it is on `main`, the list's text and the names asked for, return the new text or a refusal with its reason. Names are kept in the order given, each once. It refuses a name that is not a policy in use, a list that cannot be read, malformed frontmatter and a spec on `main`, all with status 1, and a slug with no spec with status 3.

In `src/asdlc/cli.py`, add `spec set <slug>` with a repeatable `--policy`. Copy the order of `asdlc task start`: read once, decide, then write. Get the repository and ref from `_repository`, which exits 4 with no main, and ask `git.documents_on(root, ref)` whether `intent/<slug>/spec.md` is there, without fetching. A refused run leaves the file as it was. Success prints the file's path, as `asdlc spec new` does. `asdlc spec new` does not change. Add the command to the table in `README.md`.

### Step 4: The policy indicators say they are not measured
- delivers: R18

In `src/asdlc/domain/measures.py`, change the text of `_NO_POLICY` to "policy skills are not measured yet". Neither indicator gains a number. Assert the reason for `policy-to-skill` and `policy-findings` in `tests/domain/test_measures.py`. This step needs no other.

### Step 5: The spec skill reads, records and reports the policies
- delivers: R7, R8, R9, R10, R11, R12, R13, R19

Needs steps 2 and 3. Change `plugins/asdlc/skills/generating-a-spec/SKILL.md`:

- After reading the accepted documents, run `asdlc policy list`. With no output, carry on as today: no `asdlc spec set`, no `policies` line, nothing raised about policy. When it fails, stop and say what is wrong with the list.
- Read every policy in use before writing a requirement: a repository skill from `.claude/skills/<name>/SKILL.md`, a plugin's skill by loading it.
- Read the policies against the intent and against each other, with the constraints. A conflict is an area of concern that names the policy or policies and the declared owner of each. A policy that cannot be read is named in an area of concern and is not listed as applied.
- After the body, run `asdlc spec set <slug>` with one `--policy` for each policy applied, or none when none applied. A policy is applied when what it covers includes something the spec requires or designs.
- With the draft, and in the pull request's description, say of each policy in use whether it was applied, did not apply or could not be read. Do not add a section to the spec.

Add the case `plugins/asdlc/evals/spec-with-a-policy-conflict`, tagged `generating-a-spec` and `acts`. Its `scaffold.sh` writes by hand an accepted intent, `.asdlc/policies.md`, a repository skill that conflicts with the intent, and a second, plugin policy that the run does not have. It must lint clean, which `tests/test_evals.py` checks. Patterns check that `asdlc spec set` ran, that `policies` names the first and not the second, and that an area of concern names each with its owner. In `plugins/asdlc/evals/spec-from-an-accepted-intent/case.yaml`, add a grader that `asdlc spec set` did not run.

No version is released. Since `merged-changes-reach-installs`, `plugin.json` names none, a test fails when it does, and an installed copy takes each merge to `main` by its commit. `tests/test_evals.py` also holds what the skill may run without asking, and checks the new case's scaffold and graders. Correct the two sentences of `README.md` that say no skill reads, applies or records a policy.

### Step 6: This repository declares its policies
- delivers: R16, R17

Needs step 2. Add `.asdlc/policies.md` with the eight rows of R16, each owned by Bruk Habtu and none retired: `claudecode-authoring:authoring-agents`, `authoring-hooks`, `authoring-memory`, `authoring-mods`, `authoring-rules`, `authoring-skills`, `choosing-extension-types` and `wrapping-api-calls`, each with the `claudecode-authoring:` prefix. Add `.claude/settings.json` that names the `knowhere` marketplace (the GitHub repository `bruk-io/knowhere`) and enables `claudecode-authoring@knowhere`. It sets no `permissions` or `env`, which `settings_problem` in `src/asdlc/domain/evals.py` would refuse for an eval run. In `README.md`, give the command each contributor runs: `claude plugin install claudecode-authoring@knowhere --scope project`.

## Risks

- Step 5 is the riskiest. Whether the skill reads each policy, records the right names and finds a conflict is a model's behaviour, and only paid eval runs and a live session show it. `policies` records what Claude said it applied and no check shows the spec conforms (C5).
- The new eval case can show a repository skill applied and a plugin's skill missing, not a plugin's skill applied (C7).
- Reading eight policies on every spec here costs time and context that nobody has measured (C6). If it costs too much, list fewer.
- Step 2 makes names strict. A repository with names in accepted specs fails lint until it lists them (C4).
- A misspelt or renamed plugin skill passes lint (C2). The list is kept by hand, so a policy nobody lists is silently not one (C1).
- Step 6: enabling the plugin in settings does not install it (C3), and until a contributor installs it their specs name the policies as unread. The settings also reach a replayed eval, which loads the project's settings, and what they do to a run has not been tried (C3). C3 also asks the owner to confirm that `bruk-io/knowhere` is meant to stay public.
- The list in R16 leaves out `reviewing-extensions` on the spec's judgement (C8). Adding it changes `.asdlc/policies.md` alone.
- Other open work touches `src/asdlc/cli.py`, `tests/test_cli.py` and `README.md`, pull request #145 among them. Expect conflicts.

## Proof

`just check` passes after every step.

| Requirement | Check |
|---|---|
| R1 | `tests/domain/test_policies.py`: the table of R1 gives the two policies, names of both forms and a retired one. No file, and a header with no rows, give none. |
| R2 | `tests/test_cli.py`: `policy list` prints name, tab, owner in the file's order without the retired one, `--json` the array, `-q` the names. With none in use it prints nothing, or `[]`, and exits 0. |
| R3 | `tests/domain/test_policies.py`: one case for each way the list cannot be read. `tests/test_cli.py`: `document check`, with and without a slug, reports it, and `policy list` exits 1. |
| R4 | `tests/domain/test_scaffold.py`: the line is replaced in place or added under `kind:`, and the rest is unchanged. `tests/test_cli.py`: repeats, order, `[]`, and the path printed. |
| R5 | `tests/domain/test_policies.py`: each refusal and its reason. `tests/test_cli.py`: exit 1 or 3 with the file unchanged. |
| R6 | `tests/domain/test_policies.py`: a spec on `main` is refused. `tests/test_cli.py`: the same on a real repository, and exit 4 with no main. |
| R7, R8, R10, R11 | `just eval --case spec-with-a-policy-conflict`, then `just eval --tag generating-a-spec`. R11, two policies against each other, is read by a person in the skill's text, since the case has one policy the run can read. |
| R9 | A person reads what the case's run said with the draft: each policy is given as applied, did not apply or could not be read. |
| R12 | The same case: the plugin's policy is named in an area of concern and is not in `policies`. |
| R13 | `just eval --tag generating-a-spec`: the three existing cases pass, and `spec-from-an-accepted-intent` shows `asdlc spec set` did not run. |
| R14 | `tests/domain/test_lint.py`: an undeclared name is found, a retired one is not. `tests/test_cli.py`: `document check` and `hook run lint` find it, and `asdlc document check --root examples/claims` prints nothing. |
| R15 | `tests/domain/test_lint.py`: a repository skill in use with no `SKILL.md` is found. `tests/test_cli.py`: `document check <slug>` reports it. |
| R16 | `uv run asdlc policy list` prints the eight names, each with Bruk Habtu. |
| R17 | A person installs the plugin with the command in `README.md` in a trusted checkout and sees the eight skills in a session, then writes a spec there and sees policies loaded. |
| R18 | `tests/domain/test_measures.py`, and `uv run asdlc measure list` prints the new reason for both indicators. |
| R19 | `tests/test_evals.py` passes on the new case, and `just eval --case spec-with-a-policy-conflict` passes. |
