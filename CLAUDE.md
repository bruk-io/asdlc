# asdlc

A Claude Code plugin implementing Anthropic's AI-native SDLC playbook. It is built on one rule: a document is accepted when it is on `main`.

[CONTRIBUTING.md](CONTRIBUTING.md) says how a change is set up, made, checked and merged here, and [REVIEW.md](REVIEW.md) holds the rules a review applies.

## Commands

- `just check` - `asdlc document check` on the example, formatting, ruff, mypy in strict mode over `src/` and every Python test. It does not run the hooks module's TypeScript tests. Exits non-zero on any failure. Run it before saying any change is done, and paste its result. It runs the tests in parallel, on up to eight workers.
- `just check-app` - the checks of `packages/asdlc-mcp-app`, which `just check` does not run. CI does. It fails when `view.html` is not what `view/` builds.
- `claude plugin test plugins/asdlc` - the hooks module's TypeScript tests. CI runs them and `just check` does not: run it after changing `plugins/asdlc/hooks/` or `plugins/asdlc/types/`, or a `--json` shape that `/asdlc` reads.
- `uv run pytest tests/test_cli.py` - one file's tests, or one test with `-k`, one at a time.
- `uv run asdlc requirement list --root examples/claims` - try a command against the worked example.
- `claude plugin validate .` and `claude plugin validate plugins/asdlc` - the marketplace and plugin manifests.
- `just eval` - run the plugin's eval cases with `claude plugin eval`: three runs a case, with the plugin and without it. It runs a model and spends money, so it is not part of `just check` or of CI. `just eval --tag <skill>` runs one skill's cases, and `just eval --case <name> --runs 1 --ablation none` is one cheap run of one case.
- When to run evals: before a change to a skill, a hook or `CLAUDE.md` is merged, run what can measure it and put the pass rate in the pull request: for a skill, its cases (`just eval --tag <skill>`); for a hook, `just eval` and `uv run asdlc eval start`; for `CLAUDE.md`, `uv run asdlc eval start` only, as the plugin's cases run in scaffolded repositories that never hold this file. All of them spend money, so an agent asks the person first, and says in the pull request when they were not run.

## Words

- **lint** (`asdlc document check`) judges the documents: are they well formed and consistent with each other? It reads files only.
- **guard** (`asdlc branch check`, and the hook before `git push`) judges a change: may this branch touch these files yet?
- **eval** judges the agent: does it still do the job under this configuration? There are two kinds. A skill's cases are under `plugins/asdlc/evals/`, and `just eval` runs them. A replayed task is under `.asdlc/evals/`, and `asdlc eval start` runs it. Both spend money, and neither is part of `just check`.
- **gate** means a person's decision, recorded as a merge. It is never the name of a command.
- **check** is a verb: validate without changing anything. Lint and guard are both a `check`, on different nouns.

## The command's grammar

`asdlc <noun> <verb> [target] [flags]`, as steg's command has it.

- Nouns are singular. Verbs come from a closed set: `list`, `show`, `new`, `close`, `move`, `set`, `unset`, `start`, `stop`, `check`, `watch`, `wait`. Find the verb that already means it before adding one; `hook run` is the only verb one noun owns.
- At most one positional, and it is the target. Everything else is a flag. A boolean flag is a switch.
- No aliases and no abbreviations. Never prompt.
- stdout is the result and nothing else: one record per line, tab-separated, no header. A command that succeeds with nothing to report prints nothing. Diagnostics go to stderr.
- Every command takes `-h`, `--json`, `-q`, `-v`, `--no-color`, `--no-input` and `--root`, through the `universal` decorator in `cli.py`.
- Exit status: 0 success, 1 found something wrong, 2 bad usage, 3 the target matched nothing, 4 no repository or no main, 130 interrupted.

## The loop

- An intent, its spec, its plan and its tasks are files under `intent/<slug>/`. Each is added on a branch named for it (`intent/<slug>`, `spec/<slug>`, `plan/<slug>`, `tasks/<slug>`) and accepted by a person merging that branch. An intent is ended by a `closed.md` added on `close/<slug>`, accepted by a person's merge in the same way.
- A task is built on `task/<slug>/<task>` once its `task.md` is on `main`. A small intent is built on `change/<slug>` with its plan as the first commit.
- Documents hold what a person declared. State (in force, replaced, retired, built; ready, claimed, in review, done, closed) is worked out in `src/asdlc/domain` from the files and from git, and never written into a file.

## Layout

The repository is a marketplace holding one Python package and one plugin. `.claude-plugin/marketplace.json` lists the plugins under `plugins/`.

`src/asdlc/` is the package: three layers, and one app layer that joins them. `domain` and `io` import nothing from each other. `presentation` imports `domain` and never `io`. Only `cli.py` imports from both `domain` and `io`. `tests/test_layers.py` fails when any of that is broken, and when a module sits outside the layers.

- `src/asdlc/domain/` - decides. Pure functions over data: documents, requirements, lint, the guard, tasks and their state, scaffolding. Imports nothing else here, and no files, git or printing.
- `src/asdlc/io/` - reads and writes files, git and GitHub (through `gh`), and reads a hook's stdin. It decides nothing and imports nothing from `domain`: it hands back plain values, such as a row for each open pull request.
- `src/asdlc/presentation/` - turns what the domain returned into text for a person or JSON for a hook.
- `src/asdlc/cli.py` - the app layer, and the click command. The only module that imports from both `domain` and `io`: it calls `io`, turns what comes back into the domain's records, asks `domain` to decide, and hands the answer to `presentation`.
- `src/asdlc/templates/` - a template for each kind of document, shipped in the package. `examples/claims/` - a worked example the tests read.
- `plugins/asdlc/` - the Claude Code plugin, and everything Claude Code loads: its manifest in `.claude-plugin/plugin.json`, its skills in `skills/`, their eval cases in `evals/`, and later its agents. `hooks/hooks.json` registers these command hooks: `scripts/install` when a session starts, resumes or forks, and `scripts/install restore` after `/clear`; `asdlc hook run lint` after Claude edits or writes a file; `asdlc hook run merge`, through `scripts/run-gate`, before every Bash command and before the MCP tools that merge a pull request or turn on auto-merge; `asdlc hook run guard`, also through `scripts/run-gate`, before every Bash command, where it judges the lines that push; `asdlc hook run write`, also through `scripts/run-gate`, before the GitHub MCP tools `push_files`, `create_or_update_file` and `delete_file`; `asdlc hook run grant` when a person runs `/asdlc:allow-merge`; and `asdlc hook run revoke` when a session ends. On a resume `scripts/install` runs that revoke itself, once the command is in place, so it has no hook of its own. It also registers the hooks module `register.tsx`, which is behind `/asdlc`.
- An installed plugin is a copy of `plugins/asdlc/` alone, without `src/`. So `scripts/install` installs the package at each session start: from the working tree in a checkout, every time, and otherwise from the commit the plugin's folder is named for, once for each folder. A folder named for no commit, as claude.ai leaves one, gets the tag in the script's `release`. A test holds that to the version in `pyproject.toml`, so change both together, and push the tag when the change is on `main`. `plugin.json` names no version, so every merge to `main` is offered to installed copies. It installs into the folder's own environment in `${CLAUDE_PLUGIN_DATA}`, which the hooks find through `scripts/command`, and copies that to the session's temp folder, which goes first on `PATH`. A fault in `scripts/install`, `scripts/command` or `scripts/run-gate` can refuse every merge and push for users, so test its failure paths in `tests/test_install.py` and `tests/test_gate.py`. Nothing else in the plugin may read a path above its own folder.
- In a session, the hooks and `asdlc` on `PATH` are the copy made when the session started. After editing `src/asdlc`, `uv run asdlc` runs the working tree, and a new session refreshes the copy.
- `.claude/workflows/` - saved workflows for this repository. `asdlc-loop` moves each intent as far as it goes without a person. `asdlc-workflow-generator` can write it from the skills and the code, which runs models. It is also edited by hand: put a rule added by hand into the generator's requirements too, so a later regeneration keeps it.
- `tests/` - mirrors the layers, and the layer test holds the tests to the same lines: a test under `tests/domain` imports no `io`, and one under `tests/io` no `domain`. Domain tests touch no files and no git. `tests/io/` runs each git and `gh` call on a real repository. A test that needs two layers is a test of the app layer and sits at the top of `tests/`: `test_example.py`, `test_cli.py` and `test_task_start.py` run whole commands on real files and a real git repository.

## Conventions

- Python 3.15, run through uv. click is the only runtime dependency.
- A new decision goes in `domain` as a function that takes data and returns data. Reading goes in `io`, wording in `presentation`.
- A command that changes something reads once, decides, then acts. `cli.py` reads what it needs through `io` into one record of plain data, a function in `domain` turns the record into a refusal or into what to do, and `cli.py` does it. `asdlc task start` is the one to copy: `read_start` in `cli.py`, `start` in `domain/build.py`.
- A test is at the level of what it checks. A decision, which is every refusal and its reason, is a unit test on plain data in `tests/domain`. A test runs real git only when git's own behaviour is what it checks: a branch, a push, a merge, a worktree, a checkout put back after a failure. When a decision can only be reached by running a command, it is in the wrong layer: move it to `domain` first, then test it there.
- A test that needs a git repository takes the `repository` or the `remote` fixture in `tests/conftest.py` when one of them fits, in place of having git build one. Each hands over a copy of a repository git made once in the session, so it starts no process, and the copy is the test's alone: `tests/test_fixtures.py` checks that. A clone from `remote` finds no `gh` unless the test also takes the `gh` fixture, which puts a stand-in there.
- Nearly all of the suite's time is starting git, `gh` and shells, so a test is as slow as the processes it starts. Tests run in parallel and in no fixed order: one never reads what another wrote.
- A hook says why it denied something, and never fails silently.
- A skill lands with its eval cases: one tagged with the skill's name and `acts`, one with its name and `stays-out`, and in each a grader that is a pattern and not a judge. `tests/test_evals.py` fails `just check` otherwise. Pilot a case with one run before the full three, and read what the run wrote before changing a grader. A case's `scaffold.sh` writes its documents by hand, and a test lints what each scaffold builds.
- Fix the code, not the check. Never weaken a check or a test to make it pass.
- Canadian spelling; regular hyphens, never em dashes.
