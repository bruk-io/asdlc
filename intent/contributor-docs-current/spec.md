---
kind: spec
policies: [claudecode-authoring:authoring-memory, claudecode-authoring:choosing-extension-types]
---
# Spec: Contributor documentation is current, clean and professional

## Requirements

### R1: `CONTRIBUTING.md` at the repository's root says how to set up a clone, make a change, check it and get it reviewed

It is written for a person and for an AI agent alike, and it is the starting point for both.

### R2: `README.md` links to `CONTRIBUTING.md` above its first section

### R3: `CLAUDE.md` links to `CONTRIBUTING.md` and to `REVIEW.md`

### R4: `CONTRIBUTING.md` names every program a contributor has to install, `just` among them, and what each is needed for

### R5: `CONTRIBUTING.md` says which branch each kind of change goes on, and which document has to be on `main` first

That includes a small fix, which needs no document.

### R6: `CONTRIBUTING.md` lists every check CI runs on a pull request, with a command that runs the same check locally

### R7: `CONTRIBUTING.md` says which of CI's checks `just check` leaves out

The lint of this repository's own `intent/` documents is one of them.

### R8: `CONTRIBUTING.md` says what has to be true before a pull request can be merged, who merges it, and that its review follows `REVIEW.md`

### R9: `README.md` gives the number of document templates that `src/asdlc/templates/` holds

There are five today, and it says four.

### R10: The table of commands in `README.md` has every command `asdlc` has

`asdlc eval new` is the one missing today.

### R11: Every command and fact in `CONTRIBUTING.md`, `CLAUDE.md`, `REVIEW.md` and the contributor parts of `README.md` matches the code

### R12: An agent that is given only a fresh clone and its docs gets a small change to a pull request that passes CI

It is told what to change and nothing about how this repository works.

### R13: Bruk has read the contributor docs and says they read like Bruk's own writing

### R14: `CONTRIBUTING.md` says that every pull request to this repository uses the `asdlc` tool and follows its process

It says so before the first step of making a change, and says which `asdlc` command does each step.

## Design

**`CONTRIBUTING.md` (new).** Four sections, in the order a contributor needs them: set up, make a change, check it, get it reviewed. It links to what is written elsewhere and does not repeat it. The layout, the conventions, the command's grammar and when to run evals stay in `CLAUDE.md`. The rules of a review stay in `REVIEW.md`.

- **Set up.** The programs are `git`, `uv`, `just`, `gh` and Claude Code. uv fetches Python 3.15. The tests of the loop workflow also need `node` and `jq`, and are skipped without them. The step that installs the `claudecode-authoring` plugin moves here from the README's `## Code`.
- **Make a change.** It opens with the rule in R14: an intent, its spec, its plan and its tasks are each merged before what builds on them, and `asdlc` makes each document and its branch. Then it walks one change through, from `asdlc intent new` to `asdlc task stop`, and says when a small intent is built on `change/<slug>` instead. The branches are the ones `rule` and `prerequisite` in `src/asdlc/domain/guard.py` know. A branch they do not name, such as `fix/<name>`, may change anything except the asdlc documents. It is for a small fix, which the process itself lets through with no document, and `asdlc branch check` still judges it.
- **Check it.** The list comes from `.github/workflows/ci.yml` and the `justfile`. CI runs four things that `just check` does not: `asdlc document check` on this repository's own documents, `asdlc branch check`, `claude plugin validate` on the marketplace and on the plugin, and `claude plugin test plugins/asdlc`.
- **Get it reviewed.** The ruleset on `main` requires a pull request, the CI check named `check`, and a branch that is up to date with `main`. It requires no approval. A person merges, with a merge commit, which is the only kind the repository's settings allow.

**`README.md`.** A line above `## Quickstart` links to `CONTRIBUTING.md`. `## Code` becomes a short pointer to `CONTRIBUTING.md` and `CLAUDE.md`, because what it says now moves to the first or is already in the second. The count of templates and the table of commands are corrected. Nothing else in the user guide changes.

**`CLAUDE.md`.** It gains the two links, as plain links and not as `@` imports, since an import loads the whole file into every session. Anything in it that the code does not bear out is corrected. It gains no steps, because a procedure does not belong in a file every session loads. It is 68 lines now, and stays under 200.

**`REVIEW.md`.** It changes only where a fact is wrong, and none was found while writing this spec. Its own rules call a change to it an Important finding.

**Style.** The writing follows the technical docs part of `bruk-style:writing-as-bruk`. A session that writes these docs loads that skill first, and stops when it cannot.

**No new check.** A test could hold the README's table to the commands `asdlc` has. The intent says the checks behave as they do now, so none is added. R11 is proved by going through each command and fact by hand, and the pull request says what was compared with what.

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| The docs are written using Bruk's writing style skill, requested as `writing:brukstyle` and installed as `bruk-style:writing-as-bruk`. | R13, and the design's decision on style |
| The meaning of every rule in `CLAUDE.md` and `REVIEW.md` stays the same. | The design: `CLAUDE.md` gains two links and corrections of fact, and `REVIEW.md` changes only where a fact is wrong. The pull request lists each line changed in either file |
| The code, hooks and checks behave as they do now. | The design: only `CONTRIBUTING.md`, `README.md`, `CLAUDE.md` and `REVIEW.md` change, and no check is added |

## Open questions from intent

## Areas of concern

### C1: A policy says to cut the layout from `CLAUDE.md`, and a requirement in force says part of it has to be there
- owner: Bruk Habtu

`claudecode-authoring:authoring-memory`, owned by Bruk Habtu, says to cut from `CLAUDE.md` what Claude can derive from the code, and names directory layouts. `claude-md-lists-every-hook.R1` says `CLAUDE.md` names every command that `hooks.json` registers, which can be read from that file. Both cannot hold for the list of hooks. Proposal: keep the Layout section as it is, and leave any trimming to an intent of its own.

### C2: Two of the proofs run a model and cost money
- owner: Bruk Habtu

`CLAUDE.md` asks for `uv run asdlc eval start` before a change to `CLAUDE.md` is merged. Its ceiling is $15, and the README puts the one full run so far at $4.23. R12 takes a session of its own, and its cost is not known. An agent has to ask before either. Proposal: run both once, just before the pull request is marked ready.

### C3: `just check` does not pass everywhere an agent may work
- owner: Bruk Habtu

In the cloud container this spec was written in, `just check` on `main` failed 4 of its tests, and CI passes the same commit. The container runs as root. Two of the tests are in `tests/test_install.py` and expect a folder or file to be out of reach, which root is not held to. Two are in `tests/io/test_git.py` and expect git to show a signature, and why they fail was not traced. Mending the tests is outside this intent. Proposal: `CONTRIBUTING.md` says that the tests are to be run as a user other than root, and an intent of its own covers the four tests.

### C4: The docs cannot say yet when a pull request is reviewed
- owner: Bruk Habtu

`pull-request-review.R10` has `CLAUDE.md` say when a pull request is reviewed, and its task is not built. Proposal: `CONTRIBUTING.md` says what a review applies and who merges, and leaves the timing to that task.

### C5: Nobody has said whether people without push access can contribute
- owner: Bruk Habtu

The repository is public, and every recent pull request came from its owner. `asdlc task start` pushes a branch to `origin`, which a contributor working from a fork cannot do in this repository. Proposal: the docs are written for someone who can push here, and say so.
