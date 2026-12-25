---
kind: plan
---
# Plan: Know how well asdlc works

## Files that change

- src/asdlc/domain/measures.py (new)
- src/asdlc/domain/evals.py (new)
- src/asdlc/io/git.py
- src/asdlc/io/github.py
- src/asdlc/io/evals.py (new)
- src/asdlc/presentation/text.py
- src/asdlc/presentation/data.py
- src/asdlc/cli.py
- tests/domain/test_measures.py (new)
- tests/domain/test_eval_cases.py (new)
- tests/io/test_git.py
- tests/io/test_github.py (new)
- tests/io/test_eval_runs.py (new)
- tests/test_eval_start.py (new)
- tests/test_cli.py
- .gitignore
- .asdlc/evals/ (new)
- README.md
- CLAUDE.md

## Order of work

One departure from the spec's Design: an eval case is a TOML file, `.asdlc/evals/<name>.toml`, not YAML. The standard library reads TOML, and click is this package's only runtime dependency.

### Step 1: Try that an eval run can be isolated

Groundwork for step 5. In a scratch folder, run `claude -p` with `--setting-sources project`, `--strict-mcp-config`, `--permission-mode`, `--allowed-tools`, `--max-budget-usd` and an environment built from nothing but what it needs. Give the trial a spend limit of $2, and put its record in the pull request. Record: whether it can still sign in, which settings, hooks, MCP servers and environment variables it sees, whether a tool outside the allowed ones is refused, and whether `--plugin-dir` still loads. Stop and go back to the owner when a run cannot sign in without the person's settings, when any of the person's hooks, `CLAUDE.md`, MCP servers or an environment variable not listed is visible to it, when a tool outside the allowed ones is not refused, or when `--plugin-dir` does not load (C6).

### Step 2: Plan and Design measures, from git
- delivers: R1, R2, R5

`src/asdlc/domain/measures.py` holds the spec's table of indicators and a pure function for each one computed from commits: time to a committed intent, intent churn, intent to spec, spec rework. `src/asdlc/io/git.py` gains the commits and merges of `main` with their times and files. `asdlc measure list` prints a line for every indicator, with the count of changes behind each value; one not yet computed says so.

### Step 3: Build, Test and Deploy measures, from pull requests
- delivers: R4, R6, R7, R8

`src/asdlc/io/github.py` gains closed and merged pull requests with their timelines, reviews and check runs, over REST, through the same program setting the tests stand in for. The rest of the functions go in `measures.py`, survival rate among them, since a closed intent is only on GitHub, with the stand-ins and the reasons for no number.

### Step 4: Show what a value came from
- delivers: R3

`asdlc measure show <name>` prints the changes behind a value, and both commands take `--since <date>`.

### Step 5: Eval cases
- delivers: R9, R10

`domain/evals.py` reads and checks a case, and writes one as TOML: the standard library only reads it, so the small writer has a round-trip test, a many-line prompt included. `asdlc eval new <name> --pr <number>` writes one from a merged pull request, and `asdlc eval list` lists them.

### Step 6: Run a case
- delivers: R11, R12, R16, R18, R19

`io/evals.py` makes a copy holding `from` and nothing later, with no remote, lays today's `CLAUDE.md` and `.claude/` over it and removes `.asdlc/evals/`. It runs Claude isolated as step 1 found, then adds the grading files and runs the checks from a copy kept outside the run's folder. A case passes only when every check does and nothing outside `may_change` changed, compared with the copy after today's configuration was laid over it. `asdlc eval start` takes `--runs` (1 by default), `--threshold`, `--model`, `--plugin-dir` and `--max-cost-usd`. It refuses a case whose checks pass untouched. Each run's limit is the smaller of $4 and what is left of the $15 after $1 is held back, since `claude` checks its budget between turns. A case may also list `allow`, commands a run can use besides its checks. `--threshold` is built in this step.

### Step 7: The rate and the record
- delivers: R13, R14, R15

Each run is appended to `.asdlc/eval-results.jsonl`, which `.gitignore` gains. `eval start` prints the pass rate and exits 1 under the threshold, `asdlc eval show` prints it over time, and the eval pass rate in `measure list` reads the same record.

### Step 8: Five cases, one real run, and the docs
- delivers: R17

Write five cases from this repository's merged tasks. Run one case first and read it, then the rest. Any run again after fixing a case counts inside the same $15, and past it the owner decides. Stop too when a case fails because of the isolation. Then and check three measures by hand against git (C3). `README.md` describes both commands, and `CLAUDE.md`'s Words says which `eval` is which.

## Risks

- Step 1 is the riskiest: the isolation the owner chose is untried (C6).
- A task's accepted tests may reject a good answer (C7). Step 8 is where that shows.
- The cost of building a whole task is unmeasured (C5). Step 8 spends at most $15 and records the cost of each case.
- GitHub's timeline and check-run answers are large. A measure asks only for what it needs, and an answer it cannot get gives no number and never a zero.
- With few changes the numbers are anecdotes (C8), so each is printed with its count.

## Proof

- R1, R2, R5: `tests/domain/test_measures.py`, `tests/io/test_git.py`, and `tests/test_cli.py` for the lines `measure list` prints.
- R3: `tests/test_cli.py`, `measure show`.
- R4, R6, R7, R8: `tests/domain/test_measures.py`, and `tests/io/test_github.py` on recorded answers.
- R9, R10: `tests/domain/test_eval_cases.py`, `tests/test_cli.py`.
- R16, R18, and what passes a case: unit tests in `tests/domain/test_eval_cases.py`.
- R11, R12, R19: `tests/io/test_eval_runs.py` for the copy (its commit, no remote, today's configuration, no `.asdlc/evals/`), and `tests/test_eval_start.py` with a stand-in for `claude` that records the flags and environment it was given and checks the person's checkout is unchanged. Step 1's record shows what a real run sees.
- R13, R14, R15: `tests/domain/test_eval_cases.py`, `tests/test_cli.py`.
- R17: the run of step 8, on this machine with no CI, and `just check`.
