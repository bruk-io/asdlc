---
kind: plan
---
# Plan: Build several tasks at once

## Files that change

- src/asdlc/io/git.py
- tests/io/test_git.py
- plugins/asdlc/evals/build-two-ready-tasks/scaffold.sh (new)
- tests/test_evals.py
- docs/several-builders.md (new)
- plugins/asdlc/agents/task-builder.md (new)
- plugins/asdlc/skills/building-a-task/SKILL.md
- plugins/asdlc/evals/build-two-ready-tasks/case.yaml (new)
- plugins/asdlc/evals/build-a-ready-task/case.yaml
- README.md
- CLAUDE.md

## Order of work

Step 1 is the only change under `src/asdlc`. Where the spec proposes an answer to an area of concern, the steps build that proposal. The concerns stay the owner's: a different decision changes the spec or this plan before the tasks it touches are cut.

### Step 1: A fetch that loses to another worktree is tried again
- delivers: R12

In `src/asdlc/io/git.py`, `fetch` runs `git fetch --prune origin` again when git exits non-zero, three tries in all. The tries share the one `limit`: each gets what is left of it as its `timeout`, and a try that reaches the limit is not tried again. It still returns true or false, so its callers in `src/asdlc/cli.py` do not change.

`tests/io/test_git.py` gains two tests on the `remote` fixture, with `second_clone` moving `main` and a `reference-transaction` hook that refuses the update of `origin/main`: refusing once, `fetch` returns true; refusing every time, it returns false. `test_a_fetch_gives_up_at_its_limit` stays as it is and passes.

This step depends on no other and on no model run.

### Step 2: A repository with two ready tasks

Groundwork for steps 3 and 4, with no model. `plugins/asdlc/evals/build-two-ready-tasks/scaffold.sh` (new) starts from `plugins/asdlc/evals/build-a-ready-task/scaffold.sh`:

- `main` holds `claim-steps` with its spec, its plan and two tasks of size 1 that do not depend on each other and change different files: `01-step-name` as in the old scaffold, and `02-claim-title`, on a second small file this scaffold adds. The plan and the requirements cover both.
- `check.sh` reads `git branch --show-current`. On each task's branch it passes only with that task's change, and on any other branch it fails.
- The stand-in `gh` keeps one file for each branch, written whole and moved into place, so two callers need no lock. Each pull request has a number and a link fixed by its branch. It answers the same calls as the old one and records each pull request's calls apart.
- `.gitignore` ignores `.claude/`, so the check of R2 passes there.

A test in `tests/test_evals.py` builds it, adds two worktrees with git, and runs `asdlc task start` and `asdlc task stop` for one task in each: two pull requests with different numbers, each ready with its own comment, and each check failing before its task's change. The test may make worktrees; `asdlc` and the plugin make none.

### Step 3: Try that workers can do what the design needs

Groundwork for step 4, and the trial that C4 proposes. It needs real sessions, a newly loaded agent, someone watching the prompts and money spent, so a builder does not run it by itself: who runs it and what it may spend are the owner's to say before it starts.

On step 2's repository, built outside any checkout of this one, with a throwaway agent and case that are not committed, try:

- that a subagent with `isolation: worktree` can run `asdlc task start` and `asdlc task stop`, in a session and inside an eval run;
- the name that `skills` needs for a plugin's skill, and that the skill is loaded from the start;
- which branch the worker's worktree starts from, and that after `git switch --detach` there `--resume` works;
- that an Agent call with `isolation: "worktree"` and no `name` launches a subagent and not a teammate, with agent teams enabled;
- whether graders see a worker's tool calls;
- two workers at once, three times over;
- what a check's processes do when the Bash call that runs `task stop` times out, or the worker is stopped;
- what the person is prompted for.

Write the commands, what was seen, the agent frontmatter and case settings that worked, and the cost to `docs/several-builders.md` (new), as `docs/eval-isolation.md` does, with no local path, account detail or secret.

When the worktree cannot be made in an eval run, a worker cannot run `task start` or `task stop`, the skill cannot be preloaded, graders cannot see a worker's calls, or two workers clash, stop and take it back to the owner and the spec (C4, C6) before step 4.

### Step 4: The worker, the skill's part for several tasks, and their case
- delivers: R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11

One pull request, so that no merged state holds worker branches that nothing lets go of. Read `docs/several-builders.md` first.

- `plugins/asdlc/agents/task-builder.md` (new). Frontmatter: `name`; `description`, for one of several tasks; `skills` naming `building-a-task`; `isolation: worktree`; `disallowedTools: Agent`; `maxTurns: 80`. Body: build the one task in the brief; set the fresh checkout up as the repository's instructions say; give `asdlc task stop` the longest timeout the Bash tool allows; run it for failing checks at most three times, the third with `--message`, and report a failure from outside the change the same way without changing code for it; when nothing is uncommitted, end with `git switch --detach`, and otherwise leave the checkout and report its folder.
- `plugins/asdlc/skills/building-a-task/SKILL.md`: before step 1, a part for two or more tasks named by id. More than three: say three is the limit and start none. When `git check-ignore -q .claude/worktrees/x` fails, say what to add to `.gitignore` and start none. Otherwise start one `task-builder` for each, all at once, each call with `isolation: "worktree"` and no `name`, its brief the id and `--resume` when asked, and nothing else. Do none of the numbered steps. Answer with a line for each task as R6 gives it, and say how to remove a worktree. Change "Work in the checkout the session is in" to the checkout the builder was started in, keep "run no `git worktree` command", and have the `description` cover several tasks. A worker reads the same file, so the new part says it applies to two or more ids.
- `plugins/asdlc/evals/build-two-ready-tasks/case.yaml` (new): tags `building-a-task` and `acts`, `scaffold.sh` from step 2, `Agent` in `allowed_tools`, asking for `claim-steps/01-step-name`, `claim-steps/02-claim-title` and `claim-steps/03-no-such-task`. Pattern graders: the skill loaded; workers started; both tasks started, stopped, commented on and marked ready; `git switch --detach` run at least twice; both links, `ready` and the third id in the answer; the main checkout still on `main` with its files unchanged; no `git worktree add`, push, merge or `gh pr ready` by hand.
- `plugins/asdlc/evals/build-a-ready-task/case.yaml`: a grader that no worker was started.
- `README.md`: R10's way back after a closed or interrupted run, `.worktreeinclude`, and the line "Building more than one task at once" removed from what is not built.
- `CLAUDE.md`: the plugin has an agent.

## Risks

- **Step 3 is the riskiest.** Steps 3 and 4 rest on Claude Code behaviour that was read about and not tried (C4). Step 4 cannot start until it has been.
- **Two readers of one skill.** A worker that takes the part for several tasks as its own would build nothing. It has no `Agent` tool, and the case would show the task unbuilt.
- **One task must not change.** All the `building-a-task` cases are run again in step 4.
- **Tasks that share files** are built side by side and can conflict at the second merge (C1). The case uses two tasks that change different files, so it does not show this.
- **Workers.** The person can steer a worker much less than a session (C2), and a worker that dies keeps its branch until the steps of R10 are followed (C3).
- **A shared clone and machine.** Step 1 covers the fetches. Checks that share a port or a database, ignored files a worktree lacks, and processes left after a timeout remain (C6).
- **Spend and prompts.** There is no limit in money or tokens (C7), and in a mode that does not ask, workers claim, push and open pull requests with no prompt (C8).
- **One run of the new case builds two tasks.** Nobody has measured what it costs.
- **A case folder with no `case.yaml`** exists between steps 2 and 4. Whether `just eval` accepts that is not known.
- **Choices still open** (C5): step 4 keeps one task in the person's session and has the person name the tasks. The grader added to `build-a-ready-task` rests on the first.
- **The success test** (C9) is the owner's to set and run. No step waits on it.
- **Pull request #154** (C10), open when the spec was written, has since merged. It adds workflows under `.claude/workflows/`, which these steps do not change. What happens to its building of tasks side by side is still the owner's to decide.

## Proof

`just check` passes at the end of every step. After step 4, `claude plugin validate plugins/asdlc` passes, the new case is run once as a pilot, and `just eval --tag building-a-task` runs each case three times. `build-two-ready-tasks` and `build-a-ready-task` are read grader by grader, and the other `building-a-task` cases are compared with their scores on `main`.

- **R1:** the new case shows a worker started for each task. What the brief holds, and `--resume`, are read in the skill and the agent.
- **R2:** the new case gives two pull requests from a prompt that names no worktree, leaves the main checkout unchanged and runs no `git worktree add`. The folder that git does not ignore is read in the skill.
- **R3:** `docs/several-builders.md` records that the skill was loaded in a worker from its start, and the agent's `skills` names it.
- **R4:** the new case shows a worker for each task and none built by the session. The limit of three is read in the skill.
- **R5:** the new case asks for two tasks and one id that does not exist, and both tasks reach `ready`. A draft among several is shown by no case.
- **R6:** the new case's graders find both links, `ready` and the third id in the answer. A worker that ends without a result is shown by no case.
- **R7:** read in the agent. No case shows it.
- **R8:** `build-a-ready-task` still passes, and the skill and the case give `asdlc` no `--root`.
- **R9:** in the new case each worker runs `git switch --detach`; in `build-a-ready-task` HEAD is still on the task's branch.
- **R10:** read in `README.md`.
- **R11:** the two cases and their graders, with `tests/test_evals.py` checking their shape and the new scaffold.
- **R12:** the two new tests in `tests/io/test_git.py`, and `test_a_fetch_gives_up_at_its_limit` still passes.
