---
kind: plan
---
# Plan: Contributor documentation is current, clean and professional

## Files that change

- CONTRIBUTING.md (new)
- README.md
- CLAUDE.md

## Order of work

### Step 1: `CONTRIBUTING.md` takes a contributor from a clone to a merged pull request
- delivers: R1, R4, R5, R6, R7, R8, R14, R15

Load `bruk-style:writing-as-bruk` first, and stop if it cannot be loaded. Then write `CONTRIBUTING.md` with the spec's four sections.

- **Set up.** Push access, the programs and what each is for, the clone, and a first `just check`. It says to run the tests as a user other than root (C3). The `claude plugin install claudecode-authoring@knowhere --scope project` step moves here from `## Code` in `README.md`.
- **Make a change.** The rule of R14, then one change from `asdlc intent new` to `asdlc task stop`, naming the command for each step and the merge that each step waits for. Then a table of the branches, taken from `prerequisite` and `rule` in `src/asdlc/domain/guard.py`: `intent/`, `spec/`, `plan/`, `tasks/`, `task/`, `change/`, `close/`, `archive/`, and a small fix on a name of its own.
- **Check it.** A table with a row for each check in `.github/workflows/ci.yml`, the command that runs it locally, and whether `just check` runs it.
- **Get it reviewed.** What the ruleset on `main` requires, who merges and how, and a link to `REVIEW.md`. It says nothing of when a review happens (C4).

### Step 2: `README.md` and `CLAUDE.md` point to it, and the README's errors are corrected
- delivers: R2, R3, R9, R10

In `README.md`: a line above `## Quickstart` links to `CONTRIBUTING.md`. `## Code` becomes a short pointer to `CONTRIBUTING.md` and `CLAUDE.md`. "four templates" under `## What is built, and what is not` becomes five. The table under `## Commands` gains `asdlc eval new`, with its target and `--pr`.

In `CLAUDE.md`: plain links to `CONTRIBUTING.md` and `REVIEW.md`, near the top. The Layout section stays (C1).

### Step 3: Every command and fact is compared with the code
- delivers: R11

Go through `CONTRIBUTING.md`, `CLAUDE.md`, `REVIEW.md`, and the lines of `README.md` that step 2 changed. Run each command that is free to run, and compare each other statement with the file it is about. Correct what is wrong in a file this plan lists. If `REVIEW.md` holds a wrong fact, add it to the files above with the reason. The pull request lists what was compared with what, and each line changed in `CLAUDE.md` and `REVIEW.md`.

### Step 4: An agent follows the docs, and Bruk reads them
- delivers: R12, R13

Each of these two spends money, so ask Bruk before starting either (C2).

- Run `uv run asdlc eval start`, which `CLAUDE.md` asks for when it changes, and put the pass rate in the pull request.
- Rehearse R12. Make a bare repository whose `main` holds this branch, clone it, and start a new session there with only a small fix to make. It should find its own way to a pushed branch on which every check in the "Check it" table passes. Where it goes wrong, correct the docs.

Then Bruk reads the docs in the pull request and says whether they read like Bruk's own writing.

## Risks

- Step 4 is the riskiest. The rehearsal has no GitHub behind it, so it shows the checks passing and not a pull request passing CI. R12 is fully shown by the first pull request an agent opens from a fresh clone after the merge.
- The evals and the rehearsal cost money (C2). Either may not run in a cloud container. If so, the pull request says it was not run.
- Two requirements pull `CLAUDE.md`'s layout in different directions (C1). This plan leaves it alone.
- `just check` fails four tests in the cloud container this is written in (C3). CI's result is the one that counts, and the pull request names the four.
- `README.md` is part of what a checkout's install is built from, so a checkout installs again after this change. An installed copy does not change.
- Nothing keeps the docs matching the code after the merge, since the spec adds no check.

## Proof

- **R1**: a person reads `CONTRIBUTING.md` and finds the four sections.
- **R2**: `grep -n -m1 -e CONTRIBUTING.md -e '^## ' README.md` prints the line with the link.
- **R3**: `grep -c -e CONTRIBUTING.md -e REVIEW.md CLAUDE.md` prints at least 1, and a person sees both links.
- **R4**: each program that `justfile`, `.github/workflows/ci.yml`, `.asdlc/checks` and `tests/test_loop.py` run is in "Set up".
- **R5**: the table of branches is compared with `prerequisite` and `rule` in `src/asdlc/domain/guard.py`.
- **R6** and **R7**: the table of checks is compared with each step of `.github/workflows/ci.yml` and each line of `check` in `justfile`, and each command in it is run.
- **R8**: compared with what `gh api repos/bruk-io/asdlc/rules/branches/main` and the repository's merge settings return.
- **R9**: `ls src/asdlc/templates | wc -l` prints the number the README gives.
- **R10**: each verb that `asdlc <noun> -h` lists, for every noun that `asdlc -h` lists, is in the table.
- **R11**: the list in the pull request of what was compared with what.
- **R12**: the rehearsal in step 4, and after the merge the first pull request an agent opens from a fresh clone.
- **R13**: Bruk says so on the pull request or in the project thread.
- **R14** and **R15**: a person reads the first lines of "Make a change" and of "Set up".
