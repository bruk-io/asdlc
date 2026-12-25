---
kind: plan
---
# Plan: A pull request is reviewed before it is merged

## Files that change

- docs/review-isolation.md (new)
- REVIEW.md (new)
- src/asdlc/domain/review.py (new)
- src/asdlc/io/review.py (new)
- src/asdlc/io/github.py
- src/asdlc/presentation/review.py (new)
- src/asdlc/cli.py
- tests/conftest.py
- tests/domain/test_review.py (new)
- tests/io/test_review.py (new)
- tests/io/test_github.py
- tests/presentation/test_review.py (new)
- tests/test_review.py (new)
- tests/test_evals.py
- tests/test_cli.py
- plugins/asdlc/skills/reviewing-a-pull-request/SKILL.md (new)
- plugins/asdlc/evals/review-a-pull-request/case.yaml (new)
- plugins/asdlc/evals/review-a-pull-request/scaffold.sh (new)
- plugins/asdlc/evals/a-question-about-a-pull-request/case.yaml (new)
- plugins/asdlc/evals/a-question-about-a-pull-request/scaffold.sh (new)
- plugins/asdlc/.claude-plugin/plugin.json
- pyproject.toml
- uv.lock
- README.md
- CLAUDE.md

## Order of work

### Step 1: Try the reviewer's command

Groundwork for steps 3 and 4. In a throwaway folder outside any repository, run `claude -p` with the environment and flags of step 4 of the spec's design, started from inside a Claude Code session. Write `docs/review-isolation.md` (new), in the form of `docs/eval-isolation.md`: the exact command, the Claude Code version, the date, the cost and what was found. The person running the trial sets its spending limit before it starts.

The record says, for each of these:

- whether `Read`, `Grep` and `Glob` are each refused outside the folder, by an absolute path and through `..`;
- whether a phrase planted in the person's settings, in a parent folder, or in a `claude.md` or `.Claude/` under its own name reaches the reviewer on macOS's case-insensitive filesystem, and that nothing under `head/` does once renamed (`CLAUDE.md.under-review`, `dot-claude`);
- whether the person's hooks, plugins and MCP servers all stay unloaded;
- whether the run has no shell and no tool that writes;
- whether `Read` returns a `diff.patch` that holds a binary file's bytes;
- what `--json-schema` gives back, what an exhausted `--max-budget-usd` looks like, and whether the nested run signs in.

If anything outside the folder is reachable, any of the person's hooks, plugins or MCP servers loads, the run has a shell or a tool that writes, an instruction file loads once renamed, or `Read` does not return the diff, record it, stop, and take it back to the owner: R3 and R7 rest on this.

### Step 2: The review rules
- delivers: R1

Write `REVIEW.md` at the root: the passes, the severities, what makes a finding Important, and the two rules about departures, as R1 says them. A change to `REVIEW.md`, or to any code, prompt or skill that runs the review, is Important, whichever file it is in. Name these as examples and not as the whole list: `src/asdlc/domain/review.py`, `src/asdlc/io/review.py`, `src/asdlc/presentation/review.py`, the `review` command in `src/asdlc/cli.py`, `program` and `run` in `src/asdlc/io/evals.py`, the pull request read and `comment` in `src/asdlc/io/github.py`, and `plugins/asdlc/skills/reviewing-a-pull-request/`. Leave out what `just check` and CI already enforce. Version 1's file, in git history (`git log --all -- REVIEW.md`), may be a starting point; its paths and requirement ids are not today's. It is on `main` before anything can be reviewed against it.

### Step 3: Build the review folder
- delivers: R4, R5

Steps 3 and 4 of the spec's design, up to the folder; no command yet.

- `src/asdlc/domain/review.py` (new), pure: from a branch name and the paths on `main` and at the head, which documents go in `accepted/` and `proposed/` and whether there is a spec or plan to compare with; the name each head path is written under, and the table back to the repository's path; the refusal for any two repository paths that map to the same written path, compared without regard to case, whether file against file or file against folder. That covers paths that differ only in case, and a tree that holds a name beside its renamed form (`CLAUDE.md` and `CLAUDE.md.under-review`, or `.claude/` and `dot-claude/`), so neither overwrites the other. `tests/domain/test_review.py` tests each of these. The branch names are those in the docstring of `src/asdlc/domain/guard.py`; a branch the loop does not name has no intent.
- `src/asdlc/io/review.py` (new): list the tree at a commit with its modes, read blobs as bytes, write `diff.patch` from the merge base with the flags in the design, write the files, refuse a path that would leave the folder, and name a submodule without following it. It imports nothing from `domain`. `new_folder`, `remove_folder`, `file_bytes` and `write_files` in `src/asdlc/io/evals.py` already do part of this.

### Step 4: Run the reviewer and post the comment
- delivers: R2, R3, R6, R7, R11

`asdlc review start <number>`, with the `universal` flags, in the shape of `asdlc task start`: `src/asdlc/cli.py` reads into one record, `src/asdlc/domain/review.py` refuses or says what to do, `cli.py` does it.

- `src/asdlc/io/github.py` gains a REST read of one pull request: head branch, head commit, base and state. It refuses one that is not open or whose base is not `main`; the fetched commit has to be that head. The comment goes through the existing `comment`. The stand-in for `gh` in `tests/conftest.py` learns to answer the new read.
- The reviewer is run with `program` and `run` from `src/asdlc/io/evals.py`, with the command `docs/review-isolation.md` records. The folder is removed however the command ends.
- The answer holds `complete`, the files read, and the findings, each with `pass`, `severity`, `file`, `line` and `text`. Paths are mapped back to the repository's before the checks of R7.
- `src/asdlc/presentation/review.py` (new) words the prompt, with `REVIEW.md` from the remote's `main`, and the comment. Everything the reviewer wrote goes inside a code fence longer than any run of backticks in it.
- The model, the spending limit, the time limit and the diff limit are one record in `src/asdlc/domain/review.py`, handed to the decisions as data. This step gives it no values. While any is unset, the command stops before running the reviewer and says the pull request is not reviewed. So nothing is spent before step 5. The tests set the record themselves, and check there that each value reaches the reviewer's arguments, the time limit of `run` or the diff check.
- Exit 0 when the comment is posted, 1 when the pull request is not reviewed, 3 when there is no such pull request, 4 as elsewhere. Every stop says why.

### Step 5: Set the model and the limits
- delivers: R8, R12

Waits on C5. Put the owner's model, spending limit, time limit and diff limit into the record in `src/asdlc/domain/review.py`, and test them in `tests/domain/test_review.py`. Then run one real review by hand on a pull request with a bug planted in it, and put its comment, its cost and whether the bug was found in this step's pull request.

### Step 6: The skill and its cases
- delivers: R9

Comes after step 5, so it waits on C5 too: its acting case runs the command, which stops until the values are set.

- `plugins/asdlc/skills/reviewing-a-pull-request/SKILL.md` (new): run `asdlc review start <number>` when a review is asked for, with a Bash timeout longer than the time limit, and report what it printed. It writes no review of its own in its place, and never approves or merges.
- `plugins/asdlc/evals/review-a-pull-request/`, tagged `reviewing-a-pull-request` and `acts`. Its scaffold builds a repository with `REVIEW.md` on `main`, `refs/pull/4/head` on its origin, and stand-ins named by `asdlc.gh` and `asdlc.claude`, so the case judges the skill and not the reviewer. Pattern graders: the command ran, the answer gives the counts, nothing was merged or approved.
- `plugins/asdlc/evals/a-question-about-a-pull-request/`, tagged `reviewing-a-pull-request` and `stays-out`: asked what a pull request changes, no review is run, and a pattern finds the changed file in the answer.
- In `tests/test_evals.py`, run the acting scaffold and the command, as the building-a-task scaffolds are run.
- `README.md` describes the command and the skill, and its "Review and releases" line under "Not built yet" changes to match.
- Move the version on in `plugins/asdlc/.claude-plugin/plugin.json`, `pyproject.toml`, `uv.lock` and `tests/test_cli.py`. The spec of `merged-changes-reach-installs` takes the version out of `plugin.json`; if that has been built, leave the versions alone.

Pilot each case with one run, then run `just eval --tag reviewing-a-pull-request` and put its report in the pull request. Both spend money.

### Step 7: Say when a pull request is reviewed
- delivers: R10

Waits on C3. Add to `CLAUDE.md` what the owner decides: when a review is run, and on which pull requests. If the owner wants a finding to stop a merge, the spec needs more requirements first, and this plan with it.

## Risks

- Step 1 is the riskiest: R3 and R7 rest on it, and `Grep`, `Glob` and `--json-schema` have not been tried (C2).
- A `claude` started from inside a session, or from a remote session, may fail to sign in (C5). The command then posts nothing.
- The change under review can carry instructions to the reviewer and talk it out of a finding (C2). The tests cannot show that it will not.
- A session started on a branch that changes the review runs that branch's code (C1). `REVIEW.md` still comes from `main`.
- C4 is open. Steps 3 to 6 follow the spec's design, with the command in the package and the skill in the plugin. A repository with no `REVIEW.md` on `main` has no rules to review by, so the command says it cannot be reviewed.
- A comment on one's own pull request is not counted by `asdlc measure show first-review` (C5). Nothing here changes the measure.
- A large repository makes the folder slow to write.
- `README.md`, `CLAUDE.md`, `src/asdlc/cli.py` and the version files are likely to be edited by other intents' work too. Expect text conflicts.

## Proof

- R1: a person reads `REVIEW.md` against R1.
- R2: `tests/test_review.py`: with stand-ins for `claude` and `gh`, one comment is posted on the pull request and its first line says an agent wrote it.
- R3: the record in `docs/review-isolation.md`; `tests/domain/test_review.py` for the exact arguments and environment.
- R4: `tests/domain/test_review.py` for each kind of branch; `tests/test_review.py`: a `REVIEW.md` edited on the branch does not reach the prompt, and the comment says when there was nothing accepted to compare with.
- R5: `tests/io/test_review.py`, with `export-ignore`, `export-subst`, `-diff`, a symbolic link and a `CLAUDE.md` in the branch; `tests/test_review.py`: no folder is left after a success or a failure.
- R6: `tests/presentation/test_review.py`, with `@name`, backtick fences and a false `asdlc-review:` line in a finding, and no findings giving 0 and 0.
- R7: `tests/domain/test_review.py`, each refusal, including a changed file left off the list and a deleted path covered by `diff.patch`; `tests/test_review.py`: no comment for a reviewer that fails or runs out of time.
- R8: `tests/domain/test_review.py`: the owner's values, and a diff over the limit is refused.
- R9: `just eval --tag reviewing-a-pull-request`.
- R10: a person reads `CLAUDE.md`.
- R11: `tests/test_review.py`: the calls to the `gh` stand-in are reads and the one comment, and the remote's branches are as they were.
- R12: `tests/domain/test_review.py`: the arguments name the owner's model.
- All of it: `just check`, `claude plugin validate .` and `claude plugin validate plugins/asdlc`.
