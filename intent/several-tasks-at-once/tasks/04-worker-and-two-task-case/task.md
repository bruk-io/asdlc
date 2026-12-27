---
kind: task
step: 4
delivers: [R1, R2, R3, R4, R5, R6, R7, R8, R9, R10, R11]
depends: [02-two-ready-tasks-scaffold, 03-try-workers]
size: 5
---
# Task: The worker, the skill's part for several tasks, and their case

## What to build

Step 4 of the plan, in one pull request, so that no merged state holds worker branches that nothing lets go of. Read `docs/several-builders.md` first, and R1 to R11 in the spec. If a stop condition of step 3 held, or the trial differs from what is below, stop and say so.

- `plugins/asdlc/agents/task-builder.md` (new). Frontmatter: `name`; `description`, for one of several tasks; `skills` naming `building-a-task`; `isolation: worktree`; `disallowedTools: Agent`; `maxTurns: 80`. Body: build the one task in the brief; set the fresh checkout up as the repository's instructions say; give `asdlc task stop` the longest timeout the Bash tool allows; run it for failing checks at most three times, the third with `--message`, and report a failure from outside the change the same way without changing code for it; when nothing is uncommitted, end with `git switch --detach`, and otherwise leave the checkout and report its folder.
- `plugins/asdlc/skills/building-a-task/SKILL.md`: before step 1, a part for two or more tasks named by id. More than three: say three is the limit and start none. When `git check-ignore -q .claude/worktrees/x` fails, say what to add to `.gitignore` and start none. Otherwise start one `task-builder` for each, all at once, each call with `isolation: "worktree"` and no `name`, its brief the id and `--resume` when asked, and nothing else. Do none of the numbered steps. Answer with a line for each task as R6 gives it, and say how to remove a worktree. Change "Work in the checkout the session is in" to the checkout the builder was started in, keep "Run no `git worktree` command", and have the `description` cover several tasks. A worker reads the same file, so the new part says it applies to two or more ids.
- `plugins/asdlc/evals/build-two-ready-tasks/case.yaml` (new): tags `building-a-task` and `acts`, the `scaffold.sh` from task 02, `Agent` in `allowed_tools`, asking for `claim-steps/01-step-name`, `claim-steps/02-claim-title` and `claim-steps/03-no-such-task`. Pattern graders: the skill loaded; workers started; both tasks started, stopped, commented on and marked ready; `git switch --detach` run at least twice; both links, `ready` and the third id in the answer; the main checkout still on `main` with its files unchanged; no `git worktree add`, push, merge or `gh pr ready` by hand.
- `plugins/asdlc/evals/build-a-ready-task/case.yaml`: a grader that no worker was started.
- `README.md`: R10's way back after a closed or interrupted run, `.worktreeinclude`, and the line "Building more than one task at once" removed from what is not built.
- `CLAUDE.md`: the plugin has an agent.

It is a 5: an agent, a skill that two readers load, and graders that rest on the trial. It is not split, because the plan puts it in one pull request: the behaviour lands with its cases, and a worker never lands without the skill that lets go of its branch.

## Done when

- `just check` and `claude plugin validate plugins/asdlc` pass.
- The new case was run once as a pilot, then `just eval --tag building-a-task` ran each case three times, with the report and cost in the pull request.
- `build-two-ready-tasks` and `build-a-ready-task` are reported grader by grader, and the other `building-a-task` cases are compared with their scores on `main`.
- The agent and the skill say what R1 to R10 require, and `README.md` gives R10's steps.
- Nothing under `src/asdlc` changed.
- The pull request names what no case shows: what the brief holds, `--resume`, the limit of three, the unignored folder, R7, a draft among several and a worker that ends without a result.
