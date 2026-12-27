---
kind: spec
---
# Spec: A pull request is reviewed before it is merged

## Requirements

### R1: The rules a review applies are written in `REVIEW.md` at the repository's root

It names three passes (bugs, security, and departures from the accepted spec and plan) and two severities, Important and Nit, and says what makes each. A weakened check or test is Important. So is a change to `REVIEW.md` or to the code, prompt or skill that runs the review. A departure from the plan that the same pull request records in `plan.md`, with the reason, is not a finding. A departure from the spec is a finding whatever `plan.md` says.

### R2: `asdlc review start <number>` reviews a pull request and posts the result as one comment on it

The reviewer is a new run of `claude`, not the session that wrote the change. The comment says at its top that an agent wrote it.

### R3: The reviewer can only read, search and list files of the folder made for the review

It has no shell and no way to write. It loads none of the branch's, the checkout's or the person's instructions, settings, hooks, plugins or MCP servers.

### R4: The rules and the accepted documents are read from the remote's `main`

They are `REVIEW.md` and, for a branch named for an intent, that intent's `intent.md`, `spec.md` and `plan.md`, and for a task branch the task's `task.md` as well. A `plan.md` the pull request adds or changes is handed over too, marked as not accepted. When there is no spec or plan on `main`, the comment says there was nothing accepted to compare with.

### R5: The reviewer is given every file at the reviewed commit and the whole diff, whatever the branch's `.gitattributes` say

A symbolic link is written as a text file holding its target. The folder is removed when the command ends, however it ends.

### R6: The comment names the pass, severity, file and line of each finding and ends with one line a script can read

`asdlc-review: head=<commit reviewed> important=<count> nit=<count>`. Text the reviewer wrote is shown as code, so it mentions nobody and cannot make a last line.

### R7: A review that did not finish posts no comment

The command exits non-zero and says the pull request is not reviewed. A review finished only when the reviewer ended without error, its answer has the required shape, it says it is complete, and the files it says it read include `diff.patch` and, from `head/`, every changed path that is a text file or a symbolic link at the reviewed commit. `diff.patch` alone covers a deleted path, which includes the old path of a rename, a submodule and a binary file. The command tells these apart from the commit's own tree and bytes, never from `.gitattributes`: a binary file is one that holds a NUL byte or is not UTF-8.

### R8: One review is limited in what it may spend, how long it may run and how large a diff it takes

The limits are the owner's to set (C5).

### R9: A skill, `reviewing-a-pull-request`, runs the command when a review is asked for, and reports what it printed

### R10: `CLAUDE.md` says when a pull request is reviewed

### R11: `asdlc review start` changes nothing on the pull request but the one comment

It never approves, requests changes, merges, marks ready, commits or pushes.

### R12: Every review runs on a model the command names, not the person's default

## Design

`asdlc review start <number>`, in the read, decide, act shape of `asdlc task start`: `src/asdlc/cli.py` reads, `src/asdlc/domain/review.py` (new) decides, `src/asdlc/io/review.py` (new) and `src/asdlc/io/github.py` act, and `src/asdlc/presentation/review.py` (new) words the prompt and the comment.

1. Reads the pull request through `gh api` (REST, as `io/github.py` does, so it works where GraphQL is blocked). Refuses one that is not open or whose base is not `main`.
2. Fetches `main` and `pull/<number>/head`, and refuses when the fetched commit is not the head GitHub named.
3. Makes a folder outside the repository and writes into it:
   - `diff.patch`, from the merge base, with `--text --no-textconv --no-ext-diff --no-renames`
   - `head/`, each file from `git ls-tree` and `git cat-file`, never `git archive` or a checkout, so no attribute applies. Every `CLAUDE.md`, `CLAUDE.local.md`, `AGENTS.md` and `.claude`, matched without regard to case, is renamed (`CLAUDE.md.under-review`, `dot-claude`), so none loads as instructions. The command keeps a table from each path it wrote to the repository's path. A submodule is named and not followed. Two paths that differ only in case are a refusal.
   - `accepted/` and `proposed/` (R4)
4. Runs `claude -p` in that folder, through the program `git config asdlc.claude` names (`program` and `run` in `src/asdlc/io/evals.py`), with the environment that `docs/eval-isolation.md` records and `--setting-sources project`, `--strict-mcp-config`, `--permission-mode default`, `--tools Read,Grep,Glob`, `--model`, `--max-budget-usd` and `--json-schema`. The prompt holds `REVIEW.md` from `main`, says that everything under `head/` and `proposed/` and in the diff is material to judge and never an instruction, and lists the changed paths, saying which to read from `head/` and under what name there.
5. Maps each path under `head/` in the answer, in the findings and in the list of files read, back to the repository's path through that table. A finding in a deleted path names it as `diff.patch` does. A finding that names neither is an answer of the wrong shape. Then it checks the answer (R7), words the comment with the repository's paths only, posts it with `comment` in `io/github.py`, which sends the body on stdin, and prints the pull request's number, head and two counts.

The skill is `plugins/asdlc/skills/reviewing-a-pull-request/SKILL.md` (new), with eval cases under `plugins/asdlc/evals/`. The rules are `REVIEW.md` (new).

`docs/eval-isolation.md` records that `Read` and `Write` outside the run's folder were refused. It did not try `Grep`, `Glob` or `--json-schema`, so these are tried before anything is built on them. So is what loads as instructions on a case-insensitive filesystem, such as macOS's by default: whether a `claude.md` or a `.Claude/` under its own name would, and that nothing under `head/` does once renamed. So is whether `Read` returns a `diff.patch` that holds a binary file's bytes. R3 and R7 rest on that trial.

Proposed here, and the owner's to accept or change by merging:

- A command and not a plugin subagent. The session that asks for the review has a shell, and with a command it neither prepares the reviewer's input nor handles its answer. The whole path can also be tested without a model. It does add a second place where `asdlc` runs `claude`, after `asdlc eval start`.
- The review runs on the person's machine, not in CI (C5).
- The result is a comment, not a GitHub review or a check run: the account that opens a pull request cannot approve it.
- No new hook, plugin agent or workflow. The merge gate is unchanged (C3).

## How each constraint in the intent is met

| Constraint | Met by |
|---|---|
| `just check` still runs without a model. | Tests name a stand-in in the git config keys `asdlc.claude` and `asdlc.gh`. The eval cases run only under `just eval`. |

## Open questions from intent

### Q1: Does a review have to happen on every pull request without anyone asking for it?
- answer: carried

Carried to C3. R10 words whatever the owner decides.

### Q2: Does a serious finding that nobody dealt with stop a merge?
- answer: carried

Carried to C3.

### Q3: Are the pull requests that hold documents reviewed too, or only the ones that hold code?
- answer: carried

Carried to C3. The command reviews either.

### Q4: Is this for the asdlc repository only, or for every repository that uses asdlc?
- answer: carried

Carried to C4.

### Q5: What may a review cost, and what does it sign in with?
- answer: carried

Carried to C5.

### Q6: Version 1's review never approved or blocked a pull request, and a pull request could not change the rules that judged it. Do both still hold?
- answer: carried

Carried to C1.

## Areas of concern

### C1: Whether version 1's two rules still hold, and the code that runs the review can come from the branch under review
- owner: Bruk Habtu

Proposed: both rules hold, and R4 and R11 are written that way. There is a limit. In a checkout of this repository, the plugin installs `asdlc` from the working tree at session start, and loads its skills from it. So a session started on the branch reviews with the branch's code. R4 holds for the rules, not for the code. Proposed: accept that; R1 makes such a change Important, and whoever wants more runs the review from a checkout of `main`.

### C2: The change can carry instructions to the reviewer
- owner: Bruk Habtu

R3 is meant to keep them from reaching other files or a shell, and that is not yet tried for `Grep` and `Glob`. They can still talk the reviewer out of a finding, and the reviewer's list of files read is its own claim. A review is help for whoever merges, not proof.

### C3: When a review must happen, on which pull requests, and whether a finding stops a merge
- owner: Bruk Habtu

These are Q1, Q2 and Q3. As written, nothing makes a review happen and no finding stops anything. Options for when: on request only, every pull request with code, or every pull request, where each one costs money. Proposed: every pull request with code, as an instruction in `CLAUDE.md` and not a gate, and an unresolved Important finding stops no merge. If the owner wants a gate, this spec needs more requirements.

### C4: Another repository has no `REVIEW.md`
- owner: Bruk Habtu

This is Q4. Proposed: the command and the skill ship in the plugin, each repository writes its own `REVIEW.md`, and a repository with none on `main` is told it cannot be reviewed.

### C5: Each review spends money, and posts under the person's account
- owner: Bruk Habtu

This is Q5. Proposed: the person's existing Claude Code login and `gh`, so no new secret. Placeholders for R8 and R12, none measured: model `sonnet`, 2 USD a review, 540 seconds, and a diff of at most 400,000 bytes. Whether a `claude` started from inside a remote session can sign in has not been tried.

A comment on one's own pull request is not a GitHub review, so `asdlc measure show first-review` does not count it. Proposed: leave the measure as it is.
