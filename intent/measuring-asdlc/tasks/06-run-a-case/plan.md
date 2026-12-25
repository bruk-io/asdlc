---
kind: plan
---
# Plan: Run an eval case in an isolated copy

The risk this talks through is a run that is not isolated, or not capped. `docs/eval-isolation.md` covers the run of `claude` itself. Three things it does not cover are decided here: the checks run code the run wrote, grading files are written into a folder the run controlled, and the person's cost ceiling rests on what `claude` reports.

## Files that change

- src/asdlc/domain/evals.py
- src/asdlc/io/evals.py (new)
- src/asdlc/presentation/text.py
- src/asdlc/presentation/data.py
- src/asdlc/cli.py
- tests/domain/test_eval_cases.py
- tests/io/test_eval_runs.py (new)
- tests/test_eval_start.py (new)

## Order of work

### Step 1: Decide, on plain data
- delivers: R16, R19

In `domain/evals.py`, pure functions:

- The environment of a run and of its checks: `HOME`, `USER`, `PATH`, `TMPDIR` and `LANG` from the person's, and `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`. Nothing else.
- The command for `claude`, as `docs/eval-isolation.md` records it. Allowed commands are each line of the case's `checks`, and each entry of a new optional case key, `allow`, which a person writes. `eval new` writes it empty.
- A run's limit: the smaller of $4 and what is left of the ceiling ($15, or `--max-cost-usd`) after $1 is held back. No run starts with less than $0.50 left. A run that reports no cost counts as its whole limit.
- What passes: no changed file outside `may_change`, and every check exits 0.

### Step 2: The copy
- delivers: R12

`io/evals.py` makes a folder directly under `/tmp`, runs `git init` in it, fetches `from` alone out of the person's repository and checks it out as `main`, so there is no remote, no tag and nothing later. The tracked `CLAUDE.md` and `.claude/` of the person's checkout replace the copy's, `.asdlc/evals/` is removed, and that is committed. `FETCH_HEAD` and the logs, which name the person's repository, are deleted. A clean copy is kept that the run never sees. What changed is told from the files' contents, and the run's `.git` is replaced with the clean one before any check, so nothing the run wrote there is run. Ignored files the run added are removed first.

### Step 3: Run, then judge
- delivers: R11, R18

In this order, for each case:

1. A first copy gets the grading files and runs the checks. When all pass, the case is refused and no money is spent.
2. A second copy, without them, gets the run. It has a time limit of one hour, and is stopped unless it reports the default permission mode and no MCP servers. A case is refused when the project's settings would widen what a run may do, and a run may not edit `.claude/`. Whatever a run or a check leaves running in its process group is killed.
3. The changed files are listed. When any is outside `may_change`, the run fails and no check is run, so the checks do not execute a rewritten `justfile`.
4. The grading files, read from the person's repository before the run, are written. A path that resolves outside the copy, through a link the run made, fails the run and writes nothing.
5. The checks run, with the run's environment and not the person's.

Both copies are removed, unless `--keep`, which leaves them and the run's transcript and says where.

### Step 4: The command
- delivers: R13

`asdlc eval start [<name>]` with `--runs` (1), `--threshold` (1.0), `--max-cost-usd` (15), `--model`, `--plugin-dir` and `--keep`. The plugin's folder is `--plugin-dir`, else `plugins/asdlc` under the root, else the installed `asdlc` plugin that `~/.claude/plugins/installed_plugins.json` names, else it stops and asks for the flag. One line per run: case, passed or failed or refused, cost, why. Then the rate, on stderr. Exit 1 under the threshold, a case not run counting as not passed. The program run for `claude` is the git config key `asdlc.claude`, so tests stand one in.

Step 7 of the intent's plan lists the threshold; it is built here, where the command is, and task 07 keeps the record.

## Risks

- **The run's own checks execute what it has just edited**, during the run as well as after, with the person's `HOME` and logins.
- **A check is the run's own code.** With the trimmed environment it gets no exported secret, but it can read the person's files and use their logins (C6). The owner chose no sandbox. It is said again in the README.
- **`--max-budget-usd` is checked between turns**, so a run can end a little over its limit. The $1 held back covers that; `eval start` says so if spend ever passes the ceiling.
- **A check that cannot run at all** under the trimmed environment fails before and after, so R18 does not catch it and every run fails. Each refusal and failure prints the end of the check's output, and step 8 runs one case first.
- **A grading file taken whole from the merge commit** can depend on work merged into the branch after it started. Step 8 picks cases that avoid it.

## Proof

- R16, and what passes a run: `tests/domain/test_eval_cases.py`.
- R19: the same for the environment and the flags, and `tests/test_eval_start.py` with a stand-in `claude` that records both as it received them.
- R11, R12: `tests/io/test_eval_runs.py` for the copy (its commit, no remote, no later commit, today's configuration, no `.asdlc/evals/`, a link out of the copy refused), and `tests/test_eval_start.py` for a pass, a fail, a change outside `may_change` with no check run, and a checkout left as it was.
- R13, R18: `tests/test_eval_start.py`.
